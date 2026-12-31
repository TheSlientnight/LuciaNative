"""Change only existing player scale fields. Works on stock, R3, or an imported appearance."""
from i18n import phrase, term
from dataclasses import dataclass
from pathlib import Path
import math
import struct
import tempfile

import compiler as c
import deploy
import exporter
import shapes


@dataclass(frozen=True)
class Actor:
    label: str
    model: int
    source: int
    default: float
    kit: str
    kit_hash: str
    model_count: int
    normal_count: int
    kit_count: int


LUCIA = Actor("露西亚", 0xE472B687, 0x6B13B6B43F959856, 0.942, "lucia_PRD0",
              "682cf984fdb5bdbdca89c9f70b8f36725731420205a1f1a8cc538e33ebda0978", 272, 259, 8)
JASON = Actor("杰森", 0xAE2449EF, 0xFBF1DAE41545B75D, 1.027, "jason_PRD0",
              "91cf74819a56614132dfc709e56d9f0a88703532306cf8f878d94a864b7a99e2", 232, 228, 16)
ACTORS = (LUCIA, JASON)


def require(check, reason):
    if not check:
        raise ValueError(reason)


def pack(number):
    return struct.pack("<f", number)


def scale_at(data, position):
    return round(struct.unpack_from("<f", data, position)[0], 6)


def read_stock():
    if not __debug__:
        raise RuntimeError("需要启用 Python 校验。")
    source = {k:c.getpage(k)[0] for k in (*c.SOURCES, *c.KITS)}
    expected = {**c.EXPECTED, **{a.kit:a.kit_hash for a in ACTORS}}
    for key, checksum in expected.items():
        require(c.digest(source[key]) == checksum, phrase('原始资源与 1.0.2.1 不一致，已停止。{0}', key))
    return source


def meta_site(meta, actor):
    sites = []
    for kind, length, start in c.pt(meta):
        if kind == 0xeb66d086:
            require(length % 384 == 0, "模型表记录长度有误。")
            for pos in range(start, start + length, 384):
                if struct.unpack_from("<QI", meta, pos) == (actor.source, actor.model):
                    sites.append(pos + 316)
    require(len(sites) == 1, phrase('无法唯一确定角色的身高。{0}', term(actor.label)))
    return sites[0]


def values(data):
    meta = c.payload(data['metapeds_PSIN'])
    return tuple(scale_at(meta, meta_site(meta, a)) for a in ACTORS)


def sites(stock, data, a):
    """Use ownership and stock values together. NPCs share some of the same floats."""
    meta = 'metapeds_PSIN'
    model = 'model_PSIN'
    items = 'items_PSIN'
    expected = pack(a.default)
    mp = meta_site(stock[meta], a)
    require(stock[meta][mp:mp+4] == expected and mp == meta_site(data[meta], a),
            "主角模型的身高字段已变化。")
    ref = c.payload(stock[model])
    current = c.payload(data[model])
    rows, after = c.modvars(ref,a.model), c.modvars(current,a.model)
    require(len(rows) == len(after) == a.model_count, "套装数量不匹配。")
    start = c.mkref(current,c.pt(current),current.index(c.p32(a.model))+16)
    outfit = []
    for j,(old,new) in enumerate(zip(rows,after)):
        require(old[:2] == new[:2], "套装映射已变化。")
        if pack(old[2]) == expected:
            outfit.append(start + j*32 + 28)
        else:
            require(pack(old[2]) == pack(new[2]), "特殊套装的比例已被其他工具改动。")
    require(len(outfit)==a.normal_count, "角色常规套装数量不匹配。")
    # Local PRD0 includes one base group in addition to top-level outfit keys.
    src_kit = c.indexkit(stock[a.kit])[2]
    dst_kit = c.indexkit(data[a.kit])[2]
    src_table = c.tables(c.payload(stock[items]))[2]
    dst_table = c.tables(c.payload(data[items]))[2]
    ids = [k for k,i in src_kit.items() if stock[a.kit][i+76:i+80] == expected]
    require(len(ids)==a.kit_count and all(k in dst_kit and k in dst_table and k in src_table for k in ids),
            "常驻表与独立角色资源不匹配。")
    require(all(stock[items][src_table[k]+76:src_table[k]+80] == expected for k in ids),
            "常驻表中的角色原始比例异常。")
    return {meta:[mp], model:outfit, items:[dst_table[k]+76 for k in ids], a.kit:[dst_kit[k]+76 for k in ids]}


def verify(stock, data):
    owned = set()
    result = {}
    for a,scale in zip(ACTORS, values(data)):
        require(math.isfinite(scale) and 0.5 <= scale <= 1.5, phrase('已有比例异常。{0}', term(a.label)))
        offsets = sites(stock, data, a)
        result[a.label] = {k:len(v) for k,v in offsets.items()}
        for key, group in offsets.items():
            for i in group:
                require((key,i) not in owned, "身高记录重叠。")
                owned.add((key,i))
                require(data[key][i:i+4]==pack(scale), phrase('{0} 的身高记录不一致。{1} / {2:x}', term(a.label), key, i))
    return result


def change(stock, data, lucia=None, jason=None, *, from_profile=False):
    """Return a new resource set, preserving all non-scale bytes except PSIN checksums."""
    verify(stock, data)
    result = data.copy()
    edits = {}
    targets = list(values(data))
    for n,(actor,target) in enumerate(zip(ACTORS, (lucia,jason))):
        if target is None or target == targets[n]:
            continue
        decimals = 6 if from_profile and actor == LUCIA else 3
        low,high = (.5,1.5) if decimals==6 else (actor.default,1.250)
        require(type(target) in (float,int) and math.isfinite(target)
                and low <= target <= high and abs(target-round(target,decimals))<1e-8,
                phrase('{0} 的新身高应为 {1:.3f} 至 1.250，最多三位小数。', term(actor.label), actor.default))
        targets[n] = round(target,decimals)
        for key, group in sites(stock, data, actor).items():
            for pos in group:
                edits.setdefault(key,{})[pos] = pack(targets[n])
    for key, fields in edits.items():
        chunks = c.check_chunks(data[key],False) if key in c.SOURCES else None
        view = bytearray(chunks[b'PSIN'] if chunks else data[key])
        for pos, val in fields.items():
            view[pos:pos+4] = val
        result[key] = c.rebuild(chunks,bytes(view)) if chunks else bytes(view)
    verify_delta(stock,data,result)
    require(list(values(result)) == targets, "实际写入比例与预览不一致。")
    return result


def verify_delta(stock, before, after):
    """Independent byte identity check, including untouched palettes and special outfits."""
    counts = verify(stock,after)
    require(before.keys()==after.keys(), "资源表集合发生变化。")
    allowed = {}
    for actor in ACTORS:
        for key, group in sites(stock,before,actor).items():
            allowed.setdefault(key,[]).extend(group)
    for key,left in before.items():
        right=after[key]
        if right==left:
            continue
        require(key in allowed and len(left)==len(right), phrase('非身高资源发生变化。{0}', key))
        scrub=bytearray(right)
        for pos in allowed[key]:
            scrub[pos:pos+4]=left[pos:pos+4]
        if key in c.SOURCES:
            require(right[-20:-16]==b'CHKS' and left[-20:-16]==b'CHKS', "校验字段缺失。")
            scrub[-8:-4]=left[-8:-4]
        require(scrub==left, phrase('外观或非目标数据发生变化。{0}', key))
    return counts


def inspect(game,vodka):
    folder = deploy.validate_destination(Path(vodka))
    game = c.bind_game(game)
    stock = read_stock()
    prev,stamp = shapes.previous(folder)
    data = prev or stock
    counts = verify(stock,data)
    return dict(game=game, vodka=folder, stamp=stamp, sizes=values(data), counts=counts)


def build(job, lucia, jason, dest, notify=print):
    game = c.bind_game(job["game"])
    stock = read_stock()
    current,stamp = shapes.previous(job["vodka"])
    require(stamp==job["stamp"], "预览后的外观已变化，请重新打开双人身高。")
    original = current or stock
    require(values(original)==tuple(job["sizes"]), "原身高发生变化，请重读。")
    notify("只更新两名主角的模型和常规套装比例")
    data = change(stock, original, lucia, jason)
    require(data!=original, "身高没有变化，无需重新安装。")
    require(data!=stock, "本次会移除最后的身高修改，请使用回退恢复原版。")
    dest=Path(dest)
    require(not dest.exists() or not any(dest.iterdir()), "需要新的临时目录。")
    dest.mkdir(exist_ok=True,parents=True)
    existing=c.patches(job["vodka"]/"mods",len(stamp)) if stamp else {}
    files=exporter.write_ranges(game,data,dest,notify,existing)
    notify("正在逐项复核两人身高及原有外观")
    got=exporter.readback(dest,files)
    require(got==data, "重新读取输出后，身高数据不一致。")
    counts=verify_delta(stock,original,got)
    return {"schema":1,"version":"1.0.2.1","product":exporter.NAME,"mode":"height",
            "before":job["sizes"],"after":values(got),"expected_before":stamp,
            "counts":counts,"files":files}


def install(job, lucia, jason, notify=print):
    with tempfile.TemporaryDirectory(prefix='LuciaHeight-') as temp:
        path=Path(temp)/'package'
        manifest=build(job,lucia,jason,path,notify)
        note=deploy.install(path,job["vodka"],manifest)
        actual,stamp=shapes.previous(job["vodka"])
        require(values(actual)==manifest["after"] and
                {f"loose/{exporter.NAME}/{k}":v for k,v in stamp.items()}==manifest['files'],
                "安装后核对不一致，请使用回退。")
        return phrase('露西亚 {0:.3f}    杰森 {1:.3f}\n{2}', *values(actual), term(note))

