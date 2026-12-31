"""Build a sparse body preset from decoded kit/rig bytes and a ModMee profile.

Only the selected variation supplies defaults. A missing slider keeps its
variation value. If both inputs omit it, leave it out so the game supplies
its default. Explicit zeroes, negative values and values above one are valid.
No character cache, archive, private profile or earlier build is needed.
"""
from __future__ import annotations

from i18n import phrase
import math
import re
import struct

if __package__:
    from .build_offline import fmt, indexkit, parts, preset_index, pt, rig, tags, u32
else:
    from build_offline import fmt, indexkit, parts, preset_index, pt, rig, tags, u32


# 36 named sliders, 55 control IDs. Some sliders have two independent channels.
# https://kerosene.gg/research/peds/body-shape/ (Body controls, game 1.0.2.1)
_PUBLIC = frozenset("""
    fbc18785 47164eb7 f8ca1901 377b0101 48f90678 f9bc636e 12b6dd5f
    b3e7142f 36c800c8 8a7d0c78 b2efcb7f f9dc7b4c c7717edf a064c82b 9b89a2b0
    efc858c0 74a5940e 860a629a a1aede2a b0c81e7f 9ffec641 3f088cd7
    0978bf99 596b89f1 fc1aaed3 6c83d62b a64a2b22 ee16a69c
    b65f7951 1d70bfc2 2267feeb 5a502ae2
    525a6395 7636ca63 9e37dc2e 4c92b04a b3925c52 798aa11f
    6d8264ca fb039566 ab82da7b c8a41369 5a7029e5 37657a6b c0fd5915 a981e727
    7e5f130b 49c5ac98 33c4e1ea 722b3991 e79422cf 083e8443 334633c1 efc4dbff 97d111cf
""".split())

# Additional companion channels observed in the stock 1.0.2.1 rig. Each pair
# occurs alone in at least five two-float presets. An explicit companion value
# in a body preset is meaningful even when it is zero. Never infer a value by
# negating or clearing the other channel. Do not discover IDs by co-occurrence
# in arbitrary presets, which can include unrelated face and animation inputs.
_COMPANIONS = {
    "c0fd5915": "6db5e9a1", "97d111cf": "260c5efd", "9e37dc2e": "ee5efe7c",
    "37657a6b": "7c25e2b8", "5a502ae2": "ccd04271", "f8ca1901": "dba5f186",
    "6c83d62b": "5fee9dbe", "ab82da7b": "d986861d", "860a629a": "561a14cc",
    "33c4e1ea": "a4b78de6", "798aa11f": "e6781bb4", "a981e727": "0d3e1127",
    "a1aede2a": "d4c04c88", "3f088cd7": "0ccce700", "083e8443": "54e52e85",
    "fc1aaed3": "d480a9ee", "2267feeb": "c9a021c1",
}
_BODY_IDS = _PUBLIC.union(_COMPANIONS.values())
_BASE_TAG = "36313cc7"
_PART_TAG = "6b3fb5a6"


def _available(rigdata: bytes) -> set[str]:
    """Allow only body IDs recorded as float controls in this rig."""
    if rigdata[:4] != b"PSIN":
        raise ValueError("身材数据需要解压后的 PSIN 表")
    result = set()
    for kind, size, start in pt(rigdata):
        if kind != 0xE498D0F4:
            continue
        if size % 32 or start + size > len(rigdata):
            raise ValueError("身材参数表长度错误")
        for pos in range(start, start + size, 32):
            if u32(rigdata, pos + 4) == 0x1856A200:
                result.add(fmt(u32(rigdata, pos)))
    if not result.intersection(_BODY_IDS):
        raise ValueError("未识别到兼容的身材控制通道")
    return result.intersection(_BODY_IDS)


def _value(key: str, value: float) -> float:
    if type(value) not in (int, float):
        raise ValueError(phrase('身材参数 {0} 必须是数值', key))
    try:
        number = float(value)
        stored = struct.unpack("<f", struct.pack("<f", number))[0]
    except (OverflowError, struct.error) as exc:
        raise ValueError(phrase('身材参数 {0} 超出游戏浮点范围', key)) from exc
    if not math.isfinite(stored) or (number and not stored):
        raise ValueError(phrase('身材参数 {0} 无法表示为有效的游戏浮点值', key))
    if abs(number) > 5:
        raise ValueError(phrase('身材参数 {0} 超出支持范围', key))
    return number  # Check storage precision without rounding the saved value.


def compose_controls(kitdata: bytes, variation: int, profile: dict,
                     rigdata: bytes) -> tuple[dict[str, float], list[str]]:
    """Resolve an actual outfit key, then apply only explicit body overrides.

    Returns (controls, warnings). An empty result means the caller should
    leave the existing body preset intact. Never interpret a key as an index.
    """
    if type(variation) is not int or not 0 <= variation <= 0xFFFFFFFF:
        raise ValueError("需要有效的 32 位原型组合编号")
    body = profile.get("body", {})
    if not isinstance(body, dict):
        raise ValueError("预设 body 必须是身材参数字典")
    table, items, looks = indexkit(kitdata)
    if variation not in looks:
        raise ValueError(phrase('原型中找不到组合 {0}', fmt(variation)))

    available = _available(rigdata)
    presets = preset_index(rigdata)
    warnings = []
    layers = {_BASE_TAG: {}, _PART_TAG: {}}
    missing = set()
    for item in parts(kitdata, variation)[0]:
        if item not in items:
            missing.add(fmt(item))
            continue
        attrs = tags(kitdata, table, items[item] + 40)
        # 2d497cdb marks the item type. Both body tag families on stock kits
        # use a3c85cbf. In particular, 179c8d5c is not a body preset source.
        if "a3c85cbf" not in attrs.get("2d497cdb", ()):
            continue
        for tag, layer in layers.items():
            for ref in attrs.get(tag, ()):
                pos = presets.get(int(ref, 16))
                if pos is None:
                    warnings.append(phrase('未找到部件 {0} 引用的身材预设 {1}', fmt(item), ref))
                    continue
                for key, value in rig(rigdata, pos).items():
                    if key not in available:
                        continue
                    if key in layer and layer[key] != value:
                        warnings.append(phrase('原型重复定义身材参数 {0}，采用后列的预设 {1}', key, ref))
                    layer[key] = _value(key, value)
    if missing:
        warnings.append(phrase('原型未包含以下部件，无法读取其默认值 {0}', ', '.join(sorted(missing))))

    # A broad preset and per-region overrides can appear in either order.
    controls = layers[_BASE_TAG] | layers[_PART_TAG]
    if not controls:
        warnings.append(phrase('组合 {0} 缺少可用身材默认值，仅采用明确保存的身材参数', fmt(variation)))
    skipped = []
    for key, value in body.items():
        if not isinstance(key, str) or not re.fullmatch("[0-9a-f]{8}", key):
            raise ValueError(phrase('无效的身材参数编号 {0!r}', key))
        if key not in available:
            skipped.append(key)
            continue
        controls[key] = _value(key, value)
    if skipped:
        warnings.append(phrase('已跳过未确认属于身材或当前表不支持的通道 {0}', ', '.join(sorted(skipped))))
    return controls, warnings
