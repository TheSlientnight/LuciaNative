"""Resolve ModMee source looks against local, unmodified 1.0.2.1 ped resources.

No UI, network, process access or persistent index. Only ordinary PSIN and
PRD0 data, stored as-is or in zlib blocks. Offsets refer to packs.rpf.
The optional cache argument is a read-only src_look file or its directory.
"""
from __future__ import annotations

from i18n import phrase
import re
import struct
import zlib
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

if __package__:
    from .build_offline import block, btabl, parts, pt, ptr, u16, u32
else:
    from build_offline import block, btabl, parts, pt, ptr, u16, u32


_MODELS = 0x11D1FF000
_OUTFITS = 0x11CFBF000
_KIT_START = 0x336010
_KIT_LAST = 0x8A1C010
_KIT_COUNT = 2715


class KitError(ValueError):
    """No fully verified match for the supplied profile."""


def _joaat(name: str) -> int:
    h = 0
    for byte in name.lower().encode("ascii"):
        h = ((h + byte) * 1025) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h * 9) & 0xFFFFFFFF
    return ((h ^ (h >> 11)) * 32769) & 0xFFFFFFFF


def _archive(game: Path) -> tuple[Path, int, int]:
    path = Path(game).resolve()
    if path.name.lower() != "packs.rpf":
        path /= "packs.rpf"
    info = path.stat()
    if info.st_size <= _MODELS:
        raise KitError("packs.rpf 与已验证的 1.0.2.1 版本不符。")
    return path, info.st_size, info.st_mtime_ns


def _psin(stream, offset: int, root: int):
    stream.seek(offset)
    plain = stream.read(4) == b"PSIN"
    stream.seek(offset)
    data = bytearray(stream.read(65536) if plain else block(stream))
    if len(data) < 16 or data[:4] != b"PSIN":
        raise KitError(phrase('0x{0:X} 缺少原版 PSIN。', offset))
    size = struct.unpack_from(">I", data, 4)[0]
    if not 16 <= size <= 4 * 1024 * 1024:
        raise KitError("角色表大小异常。")
    while len(data) < size:
        page = stream.read(65536) if plain else block(stream)
        if not page:
            raise KitError("角色表不完整。")
        data.extend(page)
    data = bytes(data[:size])
    tables = pt(data)
    if not any(kind == root for kind, _, _ in tables):
        raise KitError("未发现预期的原版角色表，不能使用该版本。")
    return data, tables


@lru_cache(maxsize=2)
def _catalog(archive):
    by_model, by_source, looks = {}, {}, {}
    with archive[0].open("rb") as f:
        data, tables = _psin(f, _MODELS, 0xDD77771E)
        for kind, size, start in tables:
            if kind != 0xEB66D086:
                continue
            if size % 384:
                raise KitError("角色定义记录长度不符。")
            for pos in range(start, start + size, 384):
                source, model = struct.unpack_from("<QI", data, pos)
                if model in by_model or source in by_source:
                    raise KitError("角色定义有重复标识。")
                by_model[model] = source
                by_source[source] = model
        data, tables = _psin(f, _OUTFITS, 0x890ACA98)
        for kind, size, start in tables:
            if kind != 0x100:
                continue
            if size % 24:
                raise KitError("套装目录长度不符。")
            for pos in range(start, start + size, 24):
                model, count, capacity, ref = struct.unpack_from("<I4xIIQ", data, pos)
                if not model or not count:
                    continue
                table = (ref & 0xFFFFF) - 1
                rel = ref >> 20
                if not 0 <= table < len(tables) or count > capacity or model in looks:
                    raise KitError("套装目录记录异常。")
                tag, length, base = tables[table]
                if tag != 0xA5EA6310 or rel + count * 32 > length:
                    raise KitError("套装变体不在预期的记录范围内。")
                looks[model] = tuple(
                    struct.unpack_from("<II", data, base + rel + i * 32)
                    for i in range(count)
                )
    if len(by_model) != 2714 or len(looks) != 2715:
        raise KitError("角色表不完整或不是原版 1.0.2.1。")
    return by_model, by_source, looks


def _read_kit(f, offset: int, plain: bool):
    f.seek(offset)
    data = bytearray(f.read(96) if plain else block(f))
    if data[16:20] != b"0DRP" or len(data) < 96:
        raise KitError(phrase('0x{0:X} 未找到 PRD0。', offset))
    target = max(ptr(data, 0x28) + u16(data, 0x48) * 32,
                 ptr(data, 0x38) + u16(data, 0x4C) * 16)
    if not 96 <= target <= 45_000_000:
        raise KitError("PRD0 目录长度异常。")
    while len(data) < target:
        page = f.read(target - len(data)) if plain else block(f)
        if not page:
            raise KitError("PRD0 数据不完整。")
        data.extend(page)
    # The table of contents may precede its records. One stock resource
    # at 0x495010 has the item table in a later, separately compressed page.
    directory = btabl(data)
    if not directory or any(pos < 96 for _, _, pos in directory):
        raise KitError("PRD0 部件目录异常。")
    end = max(pos + size for _, size, pos in directory)
    if end > 45_000_000:
        raise KitError("PRD0 部件记录超过大小上限。")
    while len(data) < end:
        page = f.read(end - len(data)) if plain else block(f)
        if not page:
            raise KitError("PRD0 部件记录不完整。")
        data.extend(page)
    return data


@lru_cache(maxsize=2)
def _index(archive):
    # 1.0.2.1 stores 2,715 character kits in this interval. Match only
    # variation records, never an arbitrary occurrence of a hash in the data.
    index, plain_offsets, total = defaultdict(set), set(), 0
    with archive[0].open("rb") as f:
        for offset in range(_KIT_START, _KIT_LAST + 1, 4096):
            f.seek(offset)
            head = f.read(1024)
            plain = head[16:20] == b"0DRP"
            if not plain:
                if head[:1] != b"x":
                    continue
                try:
                    head = zlib.decompressobj().decompress(head, 96)
                except zlib.error:
                    continue
                if head[16:20] != b"0DRP":
                    continue
            data = _read_kit(f, offset, plain)
            found = False
            for kind, size, pos in btabl(data):
                if kind != 0xA9D57751:
                    continue
                if size % 80 or pos < 0 or pos + size > len(data):
                    raise KitError("PRD0 变体记录越界。")
                for i in range(pos, pos + size, 80):
                    index[u32(data, i)].add(offset)
                found = True
            if found:
                total += 1
                if plain:
                    plain_offsets.add(offset)
    if total != _KIT_COUNT:
        raise KitError(phrase('角色包校验不完整（{0}/{1}），停止自动匹配。', total, _KIT_COUNT))
    return dict(index), plain_offsets


def read_donor(game: Path, offset: int) -> bytes:
    """Read the same verified PRD0 bytes used during model resolution."""
    archive = _archive(game)
    index, plain = _index(archive)
    if type(offset) is not int or not any(offset in group for group in index.values()):
        raise KitError("原型所在位置未通过角色资源目录核验。")
    with archive[0].open("rb") as stream:
        return bytes(_read_kit(stream, offset, offset in plain))


def _id(value, label):
    if type(value) is not int or not 0 <= value <= 0xFFFFFFFF:
        raise KitError(phrase('{0} 应为 32 位无符号整数。', label))
    return value


def _rows(profile, archive):
    by_model, by_source, looks = _catalog(archive)
    name = str(profile.get("look") or "").strip().lower()
    source = str(profile.get("source") or "").strip().lower()
    if source and not re.fullmatch(r"(?:0x)?[0-9a-f]{16}", source):
        if (name and name != source) or not re.fullmatch(r"[a-z0-9_]+", source):
            raise KitError("source 不是匹配的模型名或 16 位模型 ID。")
        name, source = source, ""
    if name:
        if not re.fullmatch(r"[a-z0-9_]+", name):
            raise KitError("look 必须是原版模型名。")
        model = _joaat(name)
        if model not in by_model:
            raise KitError(phrase('本机角色表中未找到模型 {0}。', name))
        if source and int(source, 16) != by_model[model]:
            raise KitError("look 与 source 对应不同角色。")
    elif source and int(source, 16) in by_source:
        model = by_source[int(source, 16)]
        name = f"0x{model:08x}"
    else:
        raise KitError("缺少可核实的 look 或 source，不能指定来源角色。")
    if model not in looks:
        raise KitError(phrase('角色 {0} 没有原生套装变体。', name))
    return [dict(name=name, model=model, source=f"{by_model[model]:016x}",
                 index=i, kit=kit, variation=variation)
            for i, (kit, variation) in enumerate(looks[model])]


def list_variants(profile: dict, game: Path) -> list[dict]:
    """Return native menu order for the model, without choosing a default."""
    return _rows(profile, _archive(game))


def _cached_items(cache, source):
    path = Path(cache)
    if path.is_dir():
        path = path / f"modmee_src_look_{source}.txt"
        if not path.is_file():
            return []
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 256 * 1024:
        raise KitError("src_look 文件不存在或大小异常。")
    lines = [s.split() for s in path.read_text("utf-8-sig").splitlines() if s.strip()]
    if len(lines) < 2 or lines[0][0].lower() != source:
        raise KitError("src_look 的模型 ID 不匹配或没有部件记录。")
    items = []
    for pair in lines[1:]:
        if len(pair) != 2 or not all(re.fullmatch("[0-9A-Fa-f]{8}", x) for x in pair):
            raise KitError("src_look 含有无法识别的部件记录。")
        items.append(int(pair[0], 16))
    return items


def resolve_kit(profile: dict, game: Path, cache: Path | None = None) -> dict:
    """Return the verified PRD0 offset and native variation hash for parts().

    kit is a native 32-bit kit ID. variation accepts either the native hash
    or the zero-based menu index. items is the complete donor list, never
    the wear overrides. Every supplied identity must agree.
    """
    archive = _archive(game)
    rows = _rows(profile, archive)
    selected = rows
    if profile.get("kit") is not None:
        kit = _id(profile["kit"], "kit")
        selected = [row for row in selected if row["kit"] == kit]
    if profile.get("variation") is not None:
        choice = _id(profile["variation"], "variation")
        selected = [row for row in selected if choice in (row["index"], row["variation"])]
    if not selected:
        raise KitError("指定的 kit 或变体与来源角色不一致。")
    items = [_id(i, "item") for i in profile.get("items") or ()]
    origin = "items"
    if not items and cache is not None:
        items = _cached_items(cache, rows[0]["source"])
        origin = "src_look"
    if len(selected) != 1 and not items:
        raise KitError(phrase('还有 {0} 个候选造型，请指定变体序号或提供完整部件清单。', len(selected)))
    index, plain = _index(archive)
    offsets = set.intersection(*(index.get(row["variation"], set()) for row in rows))
    if not offsets:
        raise KitError("没有原生角色包包含该模型的完整变体表。")
    exact, equivalent = [], []
    wanted = Counter(items)
    with archive[0].open("rb") as stream:
        for offset in sorted(offsets):
            data = _read_kit(stream, offset, offset in plain)
            for row in selected:
                ids, _ = parts(data, row["variation"])
                if not ids:
                    continue
                hit = dict(row, offset=offset)
                if not items or ids == items:
                    exact.append(hit)
                elif Counter(ids) == wanted:
                    equivalent.append(hit)
    matches = exact or equivalent
    if not matches:
        raise KitError("变体没有可解析部件或与保存的部件清单不一致。")
    if len(matches) != 1:
        raise KitError(phrase('仍有 {0} 个匹配结果，无法唯一确定来源造型。', len(matches)))
    result = matches[0]
    evidence = (f"模型 {result['model']:08x} / {result['source']}，"
                f"变体 #{result['index']}，kit {result['kit']:08x}，"
                f"variation {result['variation']:08x}，"
                f"PRD0 0x{result['offset']:X}，{len(rows)} 条模型变体全部匹配")
    if items:
        evidence += f"，{origin} {len(items)} 件" + ("逐项一致" if exact else "数量和组成一致，顺序不同")
    result["evidence"] = evidence
    return result
