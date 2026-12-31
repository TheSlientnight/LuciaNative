"""Identify the original donor from a flattened ModMee world snapshot.

Uses only the caller's item IDs and the stock game resources. Matching is by
exact membership in one native variation. Clothing, hair, tattoos and Lucia's
training level are deliberately not used to break ties.
"""
from __future__ import annotations

from i18n import phrase, term
import struct
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

if __package__:
    from . import creator_index as ci
    from .build_offline import tags
else:
    import creator_index as ci
    from build_offline import tags


_HEAD = 0x378AD10C
_CORE = {
    _HEAD: "头部", 0xEA24B45E: "眼睛", 0x3817131D: "上身",
    0x44925BFD: "下身", 0x83A664E7: "睫毛", 0x7C50AD43: "眉毛",
}
_DETAIL = {0x424F80A0, 0x9F7CE58F, 0x2B7F9BC8, 0xBB5A1E47, 0xBC5D1108}
_ITEM = struct.Struct("<II16xI60x")
_HELP = "请导入含原型信息的完整配置，或选择只更新身材。"


def _advice(detail):
    return phrase('{0}{1}', term(detail), term(_HELP))



@lru_cache(maxsize=1)
def _identities(archive):
    """Map item IDs to categories and core pieces to PRD0 resources."""
    index, plain = ci._index(archive)
    offsets = {off for group in index.values() for off in group}
    kinds, locations, body = {}, defaultdict(set), set()
    with archive[0].open("rb") as stream:
        for off in sorted(offsets):
            data = ci._read_kit(stream, off, off in plain)
            tables = ci.btabl(data)
            for key, size, base in tables:
                if key != 0xF795E8BA:
                    continue
                if size % _ITEM.size or base < 0 or base + size > len(data):
                    raise ci.KitError("原生部件表长度不符，无法核对快照。")
                rows = memoryview(data)[base:base + size]
                for i, (item, parent, kind) in enumerate(_ITEM.iter_unpack(rows)):
                    # Same inherited female head convention as compiler.configure.
                    if not kind and parent == 0xA3BFA046:
                        tag = tags(data, tables, base + i * _ITEM.size + 40)
                        if tag.get("2d497cdb") == ["f68e1ec3"]:
                            kind = _HEAD
                    if item not in kinds:
                        kinds[item] = kind
                        if not parent:
                            tag = tags(data, tables, base + i * _ITEM.size + 40)
                            # NPC regional shape controls. The separate protagonist
                            # training item (36313cc7) can change after the copy.
                            if tag.get("2d497cdb") == ["a3c85cbf"] and "6b3fb5a6" in tag:
                                body.add(item)
                    elif kinds[item] != kind:
                        raise ci.KitError(phrase('原生部件 {0:08x} 的类别不一致。', item))
                    if kind in _CORE:
                        locations[item].add(off)
    return kinds, dict(locations), body


def match_world(items: list[int], game: Path) -> dict:
    """Return a resolve_kit result, or refuse missing/conflicting/ambiguous evidence."""
    if not items or any(type(k) is not int or not 0 < k <= 0xFFFFFFFF for k in items):
        raise ci.KitError(_advice("快照缺少有效的部件清单。"))
    archive = ci._archive(game)
    by_model, _, looks = ci._catalog(archive)
    kinds, locations, body = _identities(archive)
    worn = set(items)
    core = set()
    for category, label in _CORE.items():
        values = {k for k in worn if kinds.get(k) == category}
        if len(values) != 1:
            detail = '快照未识别到{0}部件。' if not values else '快照包含多个不同的{0}部件。'
            raise ci.KitError(_advice(phrase(detail, term(label))))
        core.update(values)
    details = {k for k in worn if kinds.get(k) in _DETAIL}
    shape = worn & body
    required = core | details | shape
    possible = set.intersection(*(locations[k] for k in core))
    index, plain = ci._index(archive)
    hits = []
    if possible:
        with archive[0].open("rb") as stream:
            for model, variants in looks.items():
                # Every listed variation of this actor must belong to the
                # resource, including those the snapshot was not wearing.
                offsets = possible.intersection(index.get(variants[0][1], ()))
                if not offsets:
                    continue
                for _, v in variants[1:]:
                    offsets.intersection_update(index.get(v, ()))
                    if not offsets:
                        break
                for off in sorted(offsets):
                    data = ci._read_kit(stream, off, off in plain)
                    for i, (kit, variation) in enumerate(variants):
                        ids, _ = ci.parts(data, variation)
                        if not required.issubset(ids):
                            continue
                        if {k for k in ids if kinds.get(k) in _CORE} != core:
                            continue
                        hits.append((model, i, kit, variation, off, ids))
    if not hits:
        raise ci.KitError(_advice("未找到与快照身份、妆容和原型身材部件一致的造型。"))
    if len(hits) != 1:
        raise ci.KitError(_advice(phrase('快照同时符合 {0} 套原型，无法唯一确定变体。', len(hits))))
    model, i, kit, variation, off, ids = hits[0]
    if model not in by_model:
        raise ci.KitError(_advice("原型未登记在本机模型表中。"))
    # The world has no reliable text name. Retain the source-only name format
    # used by resolve_kit and recheck against the complete, unaltered donor.
    profile = dict(source=f"{by_model[model]:016x}", kit=kit, variation=variation, items=ids)
    result = ci.resolve_kit(profile, game)
    if (result["model"], result["index"], result["offset"]) != (model, i, off):
        raise ci.KitError(_advice("原型复核结果与快照不一致。"))
    result["evidence"] = (
        f"快照唯一匹配 {len(core)} 项身份部件、{len(details)} 项妆容和颜色、"
        f"{len(shape)} 项原型身材部件。"
        f"模型 {model:08x} / {result['source']}，变体 #{i}，kit {kit:08x}，"
        f"variation {variation:08x}，PRD0 0x{off:X}。"
    )
    return result
