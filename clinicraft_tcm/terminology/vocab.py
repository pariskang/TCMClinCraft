"""Controlled vocabularies for pattern differentiation (辨证).

The *authoritative* controlled term lists are the national standards
GB/T 16751.1-2023 (diseases, 1369 terms), GB/T 16751.2-2021 (syndromes/证候,
2060 terms) and GB/T 16751.3-2023 (treatment principles, 1276 terms), plus
GB/T 15657 (TCM disease/syndrome classification & codes).  Those full lists are
Chinese national standards and are *not* redistributable in this open harness;
:mod:`clinicraft_tcm.terminology.standards` documents how an institution wires in
the licensed term tables.

What we ship here is the **证候要素 (pattern-element)** vocabulary — the 病位 ×
病性 decomposition that the CHD-SEDD paradigm (证候要素辨证) scores with a
Macro-F1, plus the differentiation-framework enumeration.  These element sets are
compact, standard, and not themselves the copyrighted GB/T term catalogue, so the
harness can evaluate pattern-element F1 out of the box and map to GB/T syndrome
names only when the licensed table is present.
"""

from __future__ import annotations

from typing import List

# 病位 (disease location) — 证候要素 location axis.
LOCATIONS: List[str] = [
    # 脏 (viscera)
    "心", "肝", "脾", "肺", "肾", "心包",
    # 腑 (bowels)
    "胆", "胃", "大肠", "小肠", "膀胱", "三焦",
    # 奇恒之腑 / 特殊
    "胞宫", "脑", "髓",
    # 表里 / 层次
    "表", "里", "半表半里",
    # 卫气营血 (温病 layering)
    "卫", "气", "营", "血",
    # 三焦 (温病)
    "上焦", "中焦", "下焦",
    # 经络
    "经", "络", "筋", "骨", "脉", "肌肤", "关节",
    # 官窍
    "咽喉", "目", "耳", "鼻", "口", "齿", "前阴", "后阴",
]

# 病性 (disease nature) — 证候要素 nature axis. Combines deficiency/excess natures
# and pathogenic factors.
NATURES: List[str] = [
    # 虚 (deficiency)
    "气虚", "血虚", "阴虚", "阳虚", "津亏", "精亏", "气陷", "气脱", "阳脱", "亡阴", "亡阳",
    # 气血津液失调
    "气滞", "气逆", "气闭", "阳亢", "血瘀", "血热", "血寒", "出血", "动血",
    # 病理产物 / 邪
    "痰", "饮", "水停", "湿", "食积", "虫积", "脓", "结石",
    # 六淫 / 火热
    "风", "寒", "暑", "热", "火", "燥", "毒",
    # 内风 / 内生
    "内风", "内寒", "内湿", "内燥", "内火",
]

# 辨证体系 (differentiation frameworks) — see BianzhengSystem enum in schemas.
BIANZHENG_SYSTEMS: List[str] = [
    "八纲辨证", "脏腑辨证", "气血津液辨证",
    "六经辨证", "卫气营血辨证", "三焦辨证", "经络辨证",
]

# 八纲 (eight principles) — the top-level dyads.
EIGHT_PRINCIPLES = ["表", "里", "寒", "热", "虚", "实", "阴", "阳"]

# 六经 (six meridians, 伤寒) stages.
SIX_MERIDIAN_STAGES = ["太阳", "阳明", "少阳", "太阴", "少阴", "厥阴"]

# 卫气营血 (four levels, 温病).
WEI_QI_YING_XUE_LEVELS = ["卫分", "气分", "营分", "血分"]

_LOCATION_SET = frozenset(LOCATIONS)
_NATURE_SET = frozenset(NATURES)


def is_valid_location(term: str) -> bool:
    return term in _LOCATION_SET


def is_valid_nature(term: str) -> bool:
    return term in _NATURE_SET


def normalize_location(term: str) -> str:
    """Map common synonyms onto the canonical location vocabulary."""
    synonyms = {"命门": "肾", "胃脘": "胃", "胸": "肺", "膈": "上焦"}
    return synonyms.get(term, term)


def normalize_nature(term: str) -> str:
    """Map common synonyms onto the canonical nature vocabulary."""
    synonyms = {
        "水湿": "水停", "水饮": "饮", "痰湿": "痰", "痰浊": "痰",
        "瘀血": "血瘀", "郁": "气滞", "肝郁": "气滞", "火热": "火",
        "阴液亏虚": "阴虚", "津液亏虚": "津亏", "气不足": "气虚",
    }
    return synonyms.get(term, term)
