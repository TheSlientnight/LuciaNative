"""Read a single ModMee character or source snapshot without running ModMee.

Only explicit identifiers are used. An asset model, a kit and a variation
are three different keys. Resolving one into another belongs to creator_index.
"""
from __future__ import annotations

from i18n import phrase, term
import math
from pathlib import Path, PurePosixPath
import re
import stat
import zlib
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED, ZIP_STORED


MAX_TEXT = 256 * 1024
MAX_ARCHIVE = 8 * 1024 * 1024
ACTIVE = "modmee_character.txt"
WORLD = "modmee_world_d058819f.txt"
JASON = re.compile(r"(?:modmee_character_072b3ff4|character_072b3ff4_[0-9]+)\.txt", re.I)
SAVED = re.compile(r"character_[0-9a-f]{8}_[0-9]+\.txt", re.I)
SNAPSHOT = re.compile(r"modmee_(?:src_look|person)_[0-9a-f]{16}\.txt", re.I)
HASH = r"(?:0x)?[0-9a-f]{8}"
MODEL = r"(?:0x)?[0-9a-f]{16}"
PAIR = re.compile(rf"({HASH}):({HASH})", re.I)
SOURCE_NOTE = re.compile(
    rf"#\s*Source\s+({MODEL}),\s*kit\s+({HASH})(?:\s+\([^()]*\))?(?:\..*)?", re.I
)
SLOT_NAME = re.compile(r"#\s+name(?:\s+(.*))?", re.I)
UNSUPPORTED = {
    "skin": "肤色", "warmth": "肤色暖度", "skinzone": "局部肤色",
    "haircol": "发色或胡须颜色", "marks": "雀斑和痣的隐藏区域",
    "wet": "湿润度", "finish1": "皮肤表面效果", "headfrom": "独立头部来源",
    "head": "额外头部选择", "fit": "服装贴合", "cloth": "衣物形变",
    "jiggle": "动态形变", "gen": "局部身体参数", "walkstyle": "步态",
    "copyface": "额外面部复制", "full_look": "完整人物替换",
    "wearoff": "手动移除的配件", "makeup": "额外妆容",
}


def _empty():
    return dict(name="", look="", kit=None, variation=None, source="", size=None,
                body={}, face={}, wear={}, unmapped=[], items=[])


def _note(result, note):
    notes = result["unmapped"]
    if len(notes) >= 32:
        if len(notes) == 32:
            notes.append("其余不支持的字段已省略")
    elif note not in notes:
        notes.append(note)


def _check_target(name):
    if JASON.fullmatch(name):
        raise ValueError("此文件来自杰森，当前仅支持露西亚。")


def _height(token):
    value = _float(token)
    if value and not .5 <= value <= 1.5:
        raise ValueError("身高比例超出支持范围")
    return value or None


def _float(token):
    if not re.fullmatch(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", token):
        raise ValueError("参数必须是数字")
    value = float(token)
    if not math.isfinite(value) or abs(value) > 3.4028234e38:
        raise ValueError("参数超出游戏浮点范围")
    return value


def _hex(token, width=8):
    if not re.fullmatch(MODEL if width == 16 else HASH, token, re.I):
        raise ValueError(phrase('标识需要 {0} 位十六进制数字', width))
    return token.lower().removeprefix("0x")


def _identifier(out, key, value):
    if key == "source":
        value = _hex(value, 16) if value != "0" else ""
        if value == "0" * 16:
            value = ""
    elif key == "variation" and re.fullmatch(r"[0-9]{1,7}", value):
        value = int(value)
    else:
        value = int(_hex(value), 16) if value != "0" else 0
        if key == "kit" and not value:
            value = None
    if out[key] not in ("", None) and out[key] != value:
        raise ValueError(phrase('同一份配置里有冲突的 {0} 标识', key))
    out[key] = value


def _item(out, name, state, dest):
    dest.append(int(_hex(name), 16))
    if _hex(state) != "44e21c90":
        _note(out, "部件有非默认款式，仅提取部件编号")


def _text(data):
    if len(data) > MAX_TEXT:
        raise ValueError("单份配置超过 256 KiB")
    text = data.decode("utf-8-sig")
    if "\x00" in text or any(len(line) > 32768 for line in text.splitlines()):
        raise ValueError("配置包含二进制数据或过长的行")
    return text


def _snapshot(lines):
    """Source-look and person files contain a flat list of native kit pieces."""
    out = _empty()
    header = lines[0].split()
    person = header[0].lower() == "person"
    if len(header) != (4 if person else 2):
        raise ValueError("原型缓存头不完整")
    _identifier(out, "source", header[int(person)])
    out["size"] = _height(header[-1])
    if person:
        if __package__:
            from .creator_preset import _BODY_IDS
        else:
            from creator_preset import _BODY_IDS
        if lines[-1].split() != ["sure", "1"]:
            raise ValueError("原型缓存未确认或尚未写完")
        _float(header[2])
    seen = set()
    for line in lines[1:]:
        row = line.split()
        if person:
            if row[0] == "dof":
                if len(row) != 3:
                    raise ValueError("原型控制参数记录不完整")
                key, value = _hex(row[1]), _float(row[2])
                if key in seen:
                    raise ValueError("原型缓存重复定义控制参数")
                seen.add(key)
                if key in _BODY_IDS:
                    if abs(value) > 5:
                        raise ValueError("原型身材参数超出支持范围")
                    out["body"][key] = value
                continue
            if row[0] == "sure":
                if row != ["sure", "1"]:
                    raise ValueError("原型缓存未确认")
                continue
            if row[0] != "item":
                raise ValueError("无法识别原型缓存记录")
            row = row[1:]
        if len(row) != 2:
            raise ValueError("部件记录缺少编号或款式")
        _item(out, row[0], row[1], out["items"])
    if not out["source"] or not out["items"]:
        raise ValueError("原型缓存缺少模型或部件")
    return out


def _parse(data):
    lines = [s.strip() for s in _text(data).splitlines() if s.strip()]
    if not lines:
        raise ValueError("角色配置为空")
    first = lines[0].lower()
    if first.startswith("person ") or re.fullmatch(MODEL, first.split()[0]):
        return _snapshot(lines)
    out = _empty()
    if first == "modmee character 1":
        if "---" not in lines:
            raise ValueError("分享文件缺少角色内容分隔行")
        lines = lines[1:]
    else:
        start = 0
        # F5 can prepend the slot label to the complete profile (#2). Only
        # recognise known metadata. Never skip arbitrary lines to find a header.
        while start < len(lines):
            label = SLOT_NAME.fullmatch(lines[start])
            if label:
                out["name"] = (label[1] or "")[:160]
            elif not lines[start].lower().startswith("# modmee character: imported "):
                break
            start += 1
        lines = lines[start:]
        if not lines or lines[0].lower() != "# modmee profile 2":
            raise ValueError("需要 ModMee profile 2、character 1 分享文件或原型部件缓存")
        if lines[-1].lower() != "# end modmee profile 2":
            raise ValueError("角色配置缺少结尾标记，可能尚未写完")
        lines = lines[1:-1]

    for line in lines:
        if label := SLOT_NAME.fullmatch(line):
            out["name"] = (label[1] or "")[:160]
            continue
        elif line.startswith("#"):
            if m := SOURCE_NOTE.fullmatch(line):
                _identifier(out, "source", m[1])
                _identifier(out, "kit", m[2])
            continue
        field, *args = line.split()
        field = field.lower()
        if field in {"sex", "who"}:
            if len(args) == 1 and args[0].lower() in ("jason", "072b3ff4", "0x072b3ff4", "male"):
                raise ValueError("该分享文件指定杰森或男性角色，当前仅支持露西亚。")
            continue
        if field in {"---", "kind", "wearwas", "wearbase"}:
            continue
        if field in {"source", "model", "source_model", "kit", "source_kit", "variation", "source_variation", "size"} and len(args) != 1:
            raise ValueError(phrase('字段 {0} 需要一个值', field))
        if field in {"c", "face", "item"} and len(args) != 2:
            raise ValueError(phrase('字段 {0} 需要编号和值', field))
        if field == "name":
            out["name"] = " ".join(args)[:160]
        elif field == "look":
            if not args:
                continue
            if len(args) != 1 or not re.fullmatch(r"[a-zA-Z0-9_]{1,128}", args[0]):
                raise ValueError("模型名称无效")
            if re.fullmatch(MODEL, args[0], re.I):
                _identifier(out, "source", args[0])
            else:
                if out["look"] and out["look"] != args[0].lower():
                    raise ValueError("同一份配置里有冲突的原型名称")
                out["look"] = args[0].lower()
        elif field in {"source", "model", "source_model", "kit", "source_kit", "variation", "source_variation"}:
            value, = args
            key = field.removeprefix("source_")
            _identifier(out, "source" if key == "model" else key, value)
        elif field == "size":
            token, = args
            value = _height(token)
            if out["size"] is not None and out["size"] != value:
                raise ValueError("同一份配置里有冲突的身高数值")
            out["size"] = value
        elif field == "c":
            control, token = args
            key, value = _hex(control), _float(token)
            if abs(value) > 5:
                raise ValueError(phrase('身材参数 {0} 超出支持范围', key))
            if key in out["body"] and out["body"][key] != value:
                raise ValueError(phrase('同一份配置里有冲突的身材参数 {0}', key))
            out["body"][key] = value
        elif field == "face":
            control, token = args
            if not re.fullmatch(r"[a-zA-Z0-9_]{1,40}", control):
                raise ValueError("脸部参数名称无效")
            out["face"][control.lower()] = _float(token)
        elif field == "wear":
            if not args:
                raise ValueError("穿戴记录缺少栏位")
            slot, *pieces = args
            if not re.fullmatch(r"[0-9]{1,3}", slot):
                raise ValueError("穿戴栏编号无效")
            dest = out["wear"].setdefault(str(int(slot)), [])
            for piece in pieces:
                pair = PAIR.fullmatch(piece)
                if not pair:
                    raise ValueError("穿戴部件必须包含编号和款式")
                _item(out, pair[1], pair[2], dest)
            _note(out, "穿戴选择仅供核对，发型、附加妆容和纹身不会自动并入原型")
        elif field == "item":
            name, state = args
            _item(out, name, state, out["items"])
        elif field in UNSUPPORTED:
            _note(out, phrase('{0}（{1}）未转换', term(UNSUPPORTED[field]), field))
        else:
            label = field if re.fullmatch(r"[a-z0-9_]{1,32}", field) else term("未知")
            _note(out, phrase('已忽略未支持的字段（{0}）', label))
    if out["face"]:
        _note(out, "已读取脸部滑块，骨骼和网格形变需要单独映射")
    if not any(out[k] for k in ("source", "look", "body", "face", "wear", "items", "size")):
        raise ValueError("未找到可用角色数据")
    return out


def _with_active_sidecars(data, read):
    profile = _parse(data)
    ini = read("modmee.ini")
    if ini is not None:
        fields = {}
        for line in _text(ini).splitlines():
            k, eq, v = line.partition("=")
            key = k.strip().lower()
            if eq and key in {"picked", "source_model", "source_kit", "source_variation"}:
                fields[key] = re.split(r"[#;]", v, maxsplit=1)[0].strip()
        if fields.get("picked") != "0":
            for key in ("model", "kit", "variation"):
                if token := fields.get("source_" + key):
                    _identifier(profile, "source" if key == "model" else key, token)
    source = profile["source"]
    if source and not profile["items"]:
        # The only dynamic path component has already been checked as 16 hex digits.
        for path in (f"modmee_src_look_{source}.txt", f"modmee_people/modmee_person_{source}.txt"):
            cached = read(path)
            if cached is None:
                continue
            snap = _snapshot([s.strip() for s in _text(cached).splitlines() if s.strip()] or ["invalid"])
            if snap["source"] != source:
                raise ValueError("原型部件缓存与所选模型不一致")
            profile["items"] = snap["items"]
            for note in snap["unmapped"]:
                _note(profile, note)
            break
    return profile


def _single(choices):
    if len(choices) > 1:
        raise ValueError("有多个角色，请指定其中一个角色文件")
    if not choices:
        raise ValueError("未找到 ModMee 角色文件")
    return choices[0]


def _zip(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("请选择普通 ZIP 文件")
    if path.stat().st_size > MAX_ARCHIVE:
        raise ValueError("ZIP 超过 8 MiB")
    with ZipFile(path) as z:
        if len(z.infolist()) > 128 or sum(i.file_size for i in z.infolist()) > MAX_ARCHIVE:
            raise ValueError("ZIP 文件数或展开大小超限")
        entries = {}
        for info in z.infolist():
            raw = info.orig_filename
            p = PurePosixPath(raw)
            if (p.is_absolute() or ".." in p.parts or any(c in raw for c in (":", "\\", "\x00"))
                    or stat.S_ISLNK(info.external_attr >> 16) or info.flag_bits & 1):
                raise ValueError("ZIP 路径或文件类型不安全")
            if info.is_dir():
                continue
            key = p.as_posix().casefold()
            if key in entries:
                raise ValueError("ZIP 有重名条目")
            entries[key] = info

        def read(key):
            info = entries.get(key)
            if info is None:
                return None
            if info.file_size > MAX_TEXT or info.compress_type not in (ZIP_STORED, ZIP_DEFLATED):
                raise ValueError("ZIP 中的配置过大或压缩方式不支持")
            with z.open(info) as f:
                return f.read(MAX_TEXT + 1)

        names = [PurePosixPath(k) for k in entries if k.endswith(".txt")]
        active = [p for p in names if p.name == ACTIVE]
        if active:
            p = _single(active)
            profile = _with_active_sidecars(read(str(p)), lambda name: read(str(p.parent / name)))
            world = read(str(p.parent / WORLD))
            if world is not None:
                profile["_world_text"] = _text(world)
            return profile
        saved = [p for p in names if SAVED.fullmatch(p.name)]
        # A single world snapshot also works without the original profile or INI.
        if not saved:
            world_paths = [p for p in names if p.name == WORLD]
            if world_paths:
                text = _text(read(str(_single(world_paths))))
                return {**_empty(), "_world_text": text, "_world_only": True}
        p = _single(saved or names)
        _check_target(p.name)
        return _parse(read(str(p)))


def _read(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_TEXT:
        raise ValueError("配置需要是 256 KiB 以内的普通文本文件")
    with path.open("rb") as f:
        return f.read(MAX_TEXT + 1)


def load_profile(path) -> dict:
    """Read a .txt file, an active/profile folder, or a bounded in-memory ZIP.

    The active configuration alone may consult its sibling INI and matching
    source cache. Saved profiles never inherit a different active selection.
    """
    p = Path(path)
    if p.is_dir():
        if (p / ACTIVE).is_file():
            p = p / ACTIVE
        else:
            choices = [f for folder in (p, p / "modmee_saved") if folder.is_dir()
                       for f in folder.glob("character_*.txt") if SAVED.fullmatch(f.name)]
            if not choices:
                choices = [f for f in p.glob("modmee_*.txt") if SNAPSHOT.fullmatch(f.name)]
            p = _single(choices)
    if p.suffix.lower() == ".zip":
        try:
            return _zip(p)
        except (BadZipFile, zlib.error, EOFError, NotImplementedError) as error:
            raise ValueError("ZIP 损坏或格式无效") from error
    if p.suffix.lower() != ".txt":
        raise ValueError("请选择角色 TXT、ZIP 或配置目录")
    _check_target(p.name)
    data = _read(p)
    if p.name.lower() != ACTIVE:
        return _parse(data)
    root = p.parent.resolve()

    def sibling(name):
        child = root / name
        if not child.resolve().is_relative_to(root):
            raise ValueError("配置引用超出指定目录")
        return _read(child) if child.is_file() else None

    return _with_active_sidecars(data, sibling)
