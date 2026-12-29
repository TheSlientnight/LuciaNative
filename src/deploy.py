"""Swap verified native data directories only. All staging stays outside mods."""
from contextlib import contextmanager, ExitStack
import json
import os
from pathlib import Path
import re
import stat
import struct
import time
import uuid

from exporter import NAME, DLL, LOADER, checksum, sources


_HISTORY = "." + NAME + "-history"
_HEADER = struct.Struct("<8sQQIIQ")
_ARCHIVES = {"anim.rpf": 4407626384, "packs.rpf": 4798213264}
_RANGES = {
    "rig_PSIN": (0x106153000, 0x106153000 + 2113392),
    "items_PSIN": (0x11CCB2000, 0x11CF55000),
    "activities_PSIN": (0x11CF55000, 0x11CFBF000),
    "model_PSIN": (0x11CFBF000, 0x11D1FF000),
    "metapeds_PSIN": (0x11D1FF000, 0x11D1FF000 + 0x14C548),
}
_KITS = {"lucia_PRD0": 0x63B7010, "jason_PRD0": 0x63FE010, **{
    f"compat_{x:08x}": x for x in (0x2B71010, 0x55EF010, 0x587A010, 0x6CAE010)
}}


def _require(condition, msg):
    if not condition:
        raise ValueError(msg)


def _inspect(path, directory, optional=False):
    """lstat also sees broken symlinks. Reject junctions and file hard links."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        if optional:
            return None
        raise ValueError(f"缺少所需的文件或目录。{path}") from None
    valid = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    _require(valid and not stat.S_ISLNK(info.st_mode)
             and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
             f"拒绝使用链接、重解析点或类型异常的路径。{path}")
    return info


def _directory(path):
    p = Path(path)
    _require(".." not in p.parts, "请使用不含上级跳转的路径。")
    p = p.absolute()
    if os.name == "nt":
        _require(len(p.drive) == 2 and all(
            ":" not in part and part.rstrip(" .") == part for part in p.parts[1:]),
            "安装和备份需要本地磁盘上的普通目录。")
    for part in (*reversed(p.parents), p):
        _inspect(part, True)
    return p


def _folder(path):
    if not _inspect(path, True, optional=True):
        path.mkdir()
    return _directory(path)


def _hash(path):
    _require(_inspect(path, False).st_size <= 8 * 1024 * 1024, f"文件超出大小限制。{path.name}")
    return checksum(path)


def _loader(path):
    _require(_hash(path) == LOADER, "加载器校验不匹配，已保留原文件。")


def _block(path):
    size = _inspect(path, False).st_size
    bad = f"无法确认补丁块，保留原目录。{path.name}"
    _require(_HEADER.size < size <= (1 << 20) + _HEADER.size, bad)
    match = re.fullmatch(r"([A-Za-z0-9_]+)_([0-9]{3})\.bin", path.name)
    _require(match, bad)
    key, index = match.groups()
    arc = path.parent.name
    with path.open("rb") as stream:
        magic, start, total, n, flags, _ = _HEADER.unpack(stream.read(_HEADER.size))
    end = start + n
    _require(magic == b"VPATCH01" and flags == 0 and total == _ARCHIVES[arc]
             and n == size - _HEADER.size and end <= total, bad)
    _require(arc == ("anim.rpf" if key == "rig_PSIN" else "packs.rpf"), bad)
    if key in _KITS:
        _require(index == "000" and start == _KITS[key], bad)
    else:
        _require(key in _RANGES and n <= 65536, bad)
        lo, hi = _RANGES[key]
        _require(lo <= start < end <= hi and (start == lo) == (index == "000"), bad)
    return start, end


def _inventory(root):
    """No recursive walks, user-provided relative paths or unknown siblings."""
    _directory(root)
    _require({p.name for p in root.iterdir()} == {"patch"}, "原型目录包含其他文件或缺少 patch。")
    patch = _directory(root / "patch")
    found = {}
    for folder in patch.iterdir():
        _require(folder.name in _ARCHIVES, f"发现未知的补丁目录。{folder.name}")
        _inspect(folder, True)
        intervals = []
        for path in folder.iterdir():
            _require(len(found) < 512, "补丁块数量异常。")
            intervals.append(_block(path))
            found[path.relative_to(root).as_posix()] = _hash(path)
        intervals.sort()
        _require(intervals and all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:])),
                 "补丁目录为空或包含重叠区间。")
    _require(found, "原型补丁目录为空。")
    return found


def _check(root, expected):
    _require(_inventory(root) == expected, "资源与安装记录不一致，为保留外部改动已中止。")


def validate_destination(vodka):
    """Read-only check. A mistaken destination must not gain a nested mods tree."""
    root = _directory(vodka)
    _require(root != root.parent and root.name.casefold() not in {"mods", "loose", "plugins"}
             and ((root / "mods").is_dir() or (root / "plugins").is_dir()),
             "请选择已有 mods 或 plugins 子目录的加载器根目录，请勿选择 mods 或 plugins 本身。")
    mods = root / "mods"
    if _inspect(mods, True, optional=True):
        _inspect(mods / "loose", True, optional=True)
        if _inspect(mods / DLL, False, optional=True):
            _loader(mods / DLL)
    return root


def _check_siblings(loose, source, files):
    """Look only at VPATCH01 ranges under other ordinary loose mod directories."""
    if not _inspect(loose, True, optional=True):
        return
    ranges = {arc: [] for arc in _ARCHIVES}
    for rel in files:
        path = source / rel
        ranges[path.parent.name].append(_block(path))

    def plain(path, directory):
        try:
            st = path.lstat()
        except (FileNotFoundError, NotADirectoryError):
            return False
        return not getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT and (
            stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode))

    for mod in loose.iterdir():
        if mod.name.casefold() == NAME.casefold() or not plain(mod, True) or not plain(mod / "patch", True):
            continue
        for arc, spans in ranges.items():
            dest = mod / "patch" / arc
            if not spans or not plain(dest, True):
                continue
            for path in dest.iterdir():
                if path.suffix.casefold() != ".bin" or not plain(path, False):
                    continue
                with path.open("rb") as stream:
                    header = stream.read(_HEADER.size)
                    if len(header) != _HEADER.size:
                        continue
                    magic, start, total, n, flags, _ = _HEADER.unpack(header)
                    if (magic != b"VPATCH01" or total != _ARCHIVES[arc] or flags or not n
                            or start+n > total or os.fstat(stream.fileno()).st_size != _HEADER.size + n):
                        continue
                _require(not any(a < start+n and start < b for a, b in spans),
                         f"另一个模组修改了相同的资源区段，已保留原文件。请检查 {path}")


def _copy(source, to, digest):
    _directory(source.parent)
    _directory(to.parent)
    _require(_hash(source) == digest, f"复制前校验失败。{source.name}")
    with source.open("rb") as src, to.open("xb") as dst:
        dst.write(src.read())
        dst.flush()
        os.fsync(dst.fileno())
    _require(_hash(to) == digest, f"复制后校验失败。{source.name}")


def _move(src, dst):
    # Windows indexers can briefly hold a just-written folder open.
    for delay in (0.03, 0.08, 0.16, 0):
        _directory(src.parent)
        _directory(dst.parent)
        _inspect(src, src.name != DLL)
        _require(not os.path.lexists(dst), f"目标路径已存在，取消替换。{dst}")
        try:
            src.rename(dst)
            return
        except PermissionError as exc:
            if not delay or getattr(exc, "winerror", None) not in (5, 32):
                raise
            time.sleep(delay)


def _swap(undo, src, dst):
    _move(src, dst)
    undo.callback(_move, dst, src)


def _record(folder):
    _directory(folder)
    file = folder / "record.json"
    _require(_inspect(file, False).st_size <= 256 * 1024, "回退记录过大。")
    rec = json.loads(file.read_text("utf8"))
    _require(isinstance(rec, dict) and rec.get("product") == NAME and rec.get("schema") == 1
             and isinstance(rec.get("loader_added"), bool) and isinstance(rec.get("after"), dict)
             and "before" in rec and (rec["before"] is None or isinstance(rec["before"], dict)),
             "回退记录无效。")
    allowed = {"record.json"}
    if rec["before"] is not None:
        allowed.add("before")
        _check(folder / "before", rec["before"])
    _require({f.name for f in folder.iterdir()} == allowed, "备份含有其他资料，已停止。")
    return rec


@contextmanager
def _exclusive(root, create):
    history = root / _HISTORY
    if create:
        _folder(history)
    elif not _inspect(history, True, optional=True):
        raise ValueError("此目录没有通过本工具安装的可回退版本。")
    lock = history / ".busy"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError("安装目录正被占用或上次操作意外中断，请先核实备份目录。") from None
    try:
        stack = []
        for entry in history.iterdir():
            if entry == lock:
                continue
            _require(re.fullmatch(r"[0-9]{8}", entry.name),
                     f"备份目录含有未完成的操作或其他资料。{history}")
            _inspect(entry, True)
            stack.append(entry)
        stack.sort()
        _require(all(f.name == f"{j:08d}" for j, f in enumerate(stack, 1)), "回退记录不连续。")
        yield history, stack
    finally:
        lock.rmdir()
        if not any(history.iterdir()):
            history.rmdir()


def _cleanup(stage, created):
    """Only clean our own newly staged paths, never an arbitrary directory."""
    if not stage.exists():
        return
    _directory(stage)
    for file in created:
        if file.is_relative_to(stage) and file.exists():
            _directory(file.parent)
            _inspect(file, False)
            file.unlink()
    for sub in ("new/patch/anim.rpf", "new/patch/packs.rpf", "new/patch", "new", ""):
        path = stage / sub
        if _inspect(path, True, optional=True):
            path.rmdir()


def install(package: Path, vodka: Path, manifest: dict) -> str:
    """Deploy the package built by this session. Never import an executable from it."""
    root = validate_destination(vodka)
    _require(isinstance(manifest, dict) and manifest.get("product") == NAME
             and manifest.get("version") == "1.0.2.1" and manifest.get("schema") == 1,
             "原型包版本或格式不符。")
    source = _directory(Path(package) / "loose" / NAME)
    after = _inventory(source)
    _require(manifest.get("files") == {f"loose/{NAME}/{k}": v for k, v in after.items()},
             "原型数据与导出清单不一致。")
    mods = root / "mods"
    loader = mods / DLL
    active = mods / "loose" / NAME
    _require(not source.is_relative_to(root) and not root.is_relative_to(source),
             "临时原型包和游戏目录不能相互包含。")
    with _exclusive(root, True) as (history, stack):
        _check_siblings(active.parent, source, after)
        _folder(mods)
        _folder(active.parent)
        before = _inventory(active) if _inspect(active, True, optional=True) else None
        if "expected_before" in manifest:
            _require(before == manifest["expected_before"], "外观包在预览后发生了变化，请重新读取。")
        if stack:
            _require(before == _record(stack[-1])["after"], "当前原型与最近安装记录不符，已停止。")
        add_loader = not _inspect(loader, False, optional=True)
        _loader(sources() / DLL if add_loader else loader)
        if before == after and not add_loader:
            return f"当前已经是这个原型，已复核 {len(after)} 个资源块。"
        slot = history / f"{len(stack) + 1:08d}"
        stage = history / (".new-" + uuid.uuid4().hex)
        stage.mkdir()
        created = []
        try:
            new = _folder(stage / "new")
            _folder(new / "patch")
            for rel, digest in after.items():
                path = new / rel
                _folder(path.parent)
                created.append(path)
                _copy(source / rel, path, digest)
            if add_loader:
                created.append(stage / DLL)
                _copy(sources() / DLL, stage / DLL, LOADER)
            _check(new, after)
            rec = dict(product=NAME, schema=1, before=before, after=after, loader_added=add_loader)
            created.append(stage / "record.json")
            with created[-1].open("x", encoding="utf8") as f:
                json.dump(rec, f, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())
            with ExitStack() as undo:
                if before is not None:
                    _check(active, before)
                    _swap(undo, active, stage / "before")
                if add_loader:
                    _swap(undo, stage / DLL, loader)
                _swap(undo, new, active)
                _check(active, after)
                _loader(loader)
                _require(_record(stage) == rec, "回退记录写入失败。")
                _swap(undo, stage, slot)
                undo.pop_all()
        except BaseException:
            if not os.path.lexists(stage / "before") and not os.path.lexists(slot):
                _cleanup(stage, created)
            raise
    return f"已安装并复核 {len(after)} 个原型资源块。可用“回退”恢复安装前的状态。"


def rollback(vodka: Path) -> str:
    """Consume one verified backup. Never remove a pre-existing or shared loader."""
    root = _directory(vodka)
    _require(root != root.parent, "请选择实际的 vodka 目录。")
    active = root / "mods" / "loose" / NAME
    loader = root / "mods" / DLL
    with _exclusive(root, False) as (history, stack):
        _require(stack, "没有可回退的版本。")
        slot = stack[-1]
        rec = _record(slot)
        _check(active, rec["after"])
        _loader(loader)
        if len(stack) > 1:
            _require(_record(stack[-2])["after"] == rec["before"], "前一版本与回退记录不符。")
        remove_loader = rec["loader_added"] and rec["before"] is None and all(
            f.name == NAME for f in active.parent.iterdir())
        stage = history / (".undo-" + uuid.uuid4().hex)
        with ExitStack() as undo:
            _swap(undo, slot, stage)
            _swap(undo, active, stage / "new")
            if rec["before"] is not None:
                _swap(undo, stage / "before", active)
                _check(active, rec["before"])
            if remove_loader:
                _swap(undo, loader, stage / DLL)
                _loader(stage / DLL)
            _check(stage / "new", rec["after"])
            undo.pop_all()
        result = "已撤销首次安装。" if rec["before"] is None else "已恢复并复核上一版原型。"
        files = [stage / "new" / rel for rel in rec["after"]]
        if remove_loader:
            files.append(stage / DLL)
        files.append(stage / "record.json")
        try:
            _cleanup(stage, files)
        except (OSError, ValueError):
            return result + f"卸下的文件未完全清理，保存在 {stage}。"
        return result
