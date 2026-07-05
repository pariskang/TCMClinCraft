"""证候要素 → 四诊象 mapping rules (the knowledge behind the Zheng-Xiang engine).

These tables encode the standard 中医诊断学 correspondences between a pattern's
**nature/location elements** and its expected outward signs (脉 / 舌 / 面色 / 神).
The grounding engine (§4) uses them to *generate a self-consistent set of signs*
from a case's consensus pattern; the verifier uses the same tables to score
**脉症合参** — whether the model's differentiation is coherent with the signs it
observed.

They are intentionally soft (each element contributes *candidate* signs with a
weight); the engine composes contributions across a pattern's elements and the
authored `world_config` always wins over generated defaults.
"""

from __future__ import annotations

from typing import Dict, List

# --------------------------------------------------------------------------- #
# 病性 (nature) → pulse tendencies (28-pulse tokens)
# --------------------------------------------------------------------------- #
NATURE_TO_PULSE: Dict[str, List[str]] = {
    "气虚": ["虚", "弱", "缓"],
    "血虚": ["细", "涩"],
    "阴虚": ["细", "数"],
    "阳虚": ["沉", "迟", "弱", "细"],
    "亡阳": ["微"],
    "气陷": ["弱"],
    "气滞": ["弦"],
    "气逆": ["弦"],
    "血瘀": ["涩", "结", "沉"],
    "血热": ["数"],
    "血寒": ["迟", "紧"],
    "痰": ["滑", "弦"],
    "饮": ["弦", "滑"],
    "水停": ["沉"],
    "湿": ["濡", "缓", "滑"],
    "食积": ["滑", "实"],
    "阳亢": ["弦", "数"],
    "寒": ["迟", "紧", "沉"],
    "热": ["数", "洪", "滑"],
    "火": ["数", "洪"],
    "燥": ["细", "数"],
    "风": ["浮"],
    "内风": ["弦"],
    "暑": ["数", "洪"],
    "毒": ["数"],
}

# 病位 (location) → pulse *position* the abnormality tends to surface in.
LOCATION_TO_PULSE_POSITION: Dict[str, List[str]] = {
    "表": ["浮"],
    "里": ["沉"],
    "心": ["寸左"],
    "肺": ["寸右"],
    "肝": ["关左"],
    "胆": ["关左"],
    "脾": ["关右"],
    "胃": ["关右"],
    "肾": ["尺左", "尺右"],
    "膀胱": ["尺左"],
}

# --------------------------------------------------------------------------- #
# 病性 (nature) → tongue labels
# --------------------------------------------------------------------------- #
NATURE_TO_TONGUE: Dict[str, List[str]] = {
    "气虚": ["淡红", "薄白"],
    "血虚": ["淡白", "瘦薄"],
    "阴虚": ["红", "少苔", "裂纹"],
    "阳虚": ["淡白", "胖大", "齿痕", "白苔", "润"],
    "气滞": ["淡红", "薄白"],
    "血瘀": ["青紫", "瘀斑"],
    "血热": ["绛", "红"],
    "痰": ["胖大", "腻", "白苔"],
    "饮": ["胖大", "滑", "白苔"],
    "水停": ["胖大", "齿痕", "滑"],
    "湿": ["腻", "白苔"],
    "食积": ["厚", "腻", "腐"],
    "阳亢": ["红", "黄苔"],
    "寒": ["淡白", "白苔", "润"],
    "热": ["红", "黄苔"],
    "火": ["红", "绛", "黄苔", "燥"],
    "燥": ["红", "少苔", "燥"],
    "风": ["薄白"],
    "毒": ["绛", "点刺"],
}

# --------------------------------------------------------------------------- #
# 病性 (nature) → face colour (面色) descriptor
# --------------------------------------------------------------------------- #
NATURE_TO_COMPLEXION: Dict[str, str] = {
    "阳虚": "㿠白少华",
    "气虚": "淡白无华",
    "血虚": "萎黄无华",
    "阴虚": "颧红",
    "热": "面赤",
    "火": "满面通红",
    "血瘀": "面色晦暗青紫",
    "寒": "面白青",
    "湿": "面黄垢腻",
    "水停": "面色黧黑",
}

# 病位 → face colour override (五色主病 by 脏).
LOCATION_TO_COMPLEXION: Dict[str, str] = {
    "肾": "面色黧黑",
    "肝": "面色青",
    "脾": "面色萎黄",
    "肺": "面色淡白",
    "心": "面色赤",
}

# --------------------------------------------------------------------------- #
# 病性 severity → 神 (spirit)
# --------------------------------------------------------------------------- #
NATURE_TO_SHEN: Dict[str, str] = {
    "亡阳": "失神",
    "亡阴": "失神",
    "气脱": "失神",
    "阳脱": "失神",
    "阳虚": "少神",
    "气虚": "少神",
    "血虚": "少神",
    "阴虚": "少神",
}

# --------------------------------------------------------------------------- #
# 治法 (treatment principle) canonical phrasing per nature (for consistency check)
# --------------------------------------------------------------------------- #
NATURE_TO_PRINCIPLE: Dict[str, List[str]] = {
    "气虚": ["补气", "益气", "健脾", "培土"],
    "血虚": ["补血", "养血"],
    "阴虚": ["滋阴", "养阴", "育阴", "潜阳"],
    "阳虚": ["温阳", "补阳", "温补", "温肾", "壮阳", "回阳"],
    "气陷": ["升阳", "举陷", "升提", "益气"],
    "气滞": ["理气", "行气", "疏肝", "解郁", "疏"],
    "气逆": ["降逆", "和胃", "平"],
    "血瘀": ["活血", "化瘀", "祛瘀", "通脉", "通络"],
    "痰": ["化痰", "祛痰", "涤痰"],
    "饮": ["化饮", "温化", "蠲饮"],
    "水停": ["利水", "渗湿", "行水"],
    "湿": ["祛湿", "化湿", "利湿", "燥湿", "渗湿"],
    "食积": ["消食", "导滞", "消导"],
    "寒": ["温", "散寒", "祛寒", "温经"],
    "热": ["清热", "泻火", "清", "解表"],
    "火": ["泻火", "清热", "清火", "泻"],
    "燥": ["润燥", "生津", "润"],
    "风": ["祛风", "疏风", "解表", "疏散", "散", "疏"],
    "内风": ["熄风", "息风", "平肝", "潜阳", "镇肝"],
    "阳亢": ["平肝", "潜阳", "镇肝", "清火"],
    "毒": ["解毒", "败毒"],
    "暑": ["清暑", "解暑"],
}

# --------------------------------------------------------------------------- #
# 方证对应 (formula ↔ pattern) — a compact seed table.
# The full 8万方剂库 (formula DB) is wired via resources/formula_db; this table
# gives canonical exemplars so 方证对应 scoring works out of the box.
# Each entry: formula → the pattern-element signature it classically treats.
# --------------------------------------------------------------------------- #
FORMULA_PATTERN_SEED: Dict[str, Dict[str, List[str]]] = {
    "小柴胡汤": {"location": ["半表半里", "胆"], "nature": ["热"], "note": "少阳证"},
    "补中益气汤": {"location": ["脾", "胃"], "nature": ["气虚", "气陷"]},
    "血府逐瘀汤": {"location": ["血", "胸"], "nature": ["血瘀", "气滞"]},
    "附子理中汤": {"location": ["脾", "肾"], "nature": ["阳虚", "寒"]},
    "四神丸": {"location": ["脾", "肾"], "nature": ["阳虚"], "note": "五更泄泻"},
    "理中丸": {"location": ["脾", "胃"], "nature": ["阳虚", "寒"]},
    "六味地黄丸": {"location": ["肾", "肝"], "nature": ["阴虚"]},
    "肾气丸": {"location": ["肾"], "nature": ["阳虚"]},
    "四君子汤": {"location": ["脾", "胃"], "nature": ["气虚"]},
    "四物汤": {"location": ["肝", "血"], "nature": ["血虚"]},
    "逍遥散": {"location": ["肝", "脾"], "nature": ["气滞", "血虚"]},
    "龙胆泻肝汤": {"location": ["肝", "胆"], "nature": ["火", "湿", "热"]},
    "参苓白术散": {"location": ["脾", "肺"], "nature": ["气虚", "湿"]},
    "半夏泻心汤": {"location": ["脾", "胃"], "nature": ["寒", "热", "痞"]},
    "葛根芩连汤": {"location": ["脾", "大肠"], "nature": ["热", "湿"]},
    "白头翁汤": {"location": ["大肠"], "nature": ["热", "毒"]},
    "银翘散": {"location": ["卫", "肺"], "nature": ["风", "热"]},
    "麻黄汤": {"location": ["表", "肺"], "nature": ["风", "寒"]},
    "桂枝汤": {"location": ["表"], "nature": ["风", "寒"]},
    "藿香正气散": {"location": ["脾", "胃"], "nature": ["湿", "寒"]},
    "平胃散": {"location": ["脾", "胃"], "nature": ["湿"]},
    "二陈汤": {"location": ["脾", "肺"], "nature": ["痰", "湿"]},
    "温胆汤": {"location": ["胆", "胃"], "nature": ["痰", "热"]},
    "归脾汤": {"location": ["心", "脾"], "nature": ["气虚", "血虚"]},
    "天麻钩藤饮": {"location": ["肝"], "nature": ["内风", "阳亢"]},
    "镇肝熄风汤": {"location": ["肝", "肾"], "nature": ["内风", "阴虚"]},
    "补阳还五汤": {"location": ["络", "血"], "nature": ["气虚", "血瘀"]},
}

# --------------------------------------------------------------------------- #
# 症状 → 证候要素 hints (for reverse inference / heuristic differentiation).
# Not a substitute for real 辨证; a compact keyword prior.
# --------------------------------------------------------------------------- #
SYMPTOM_HINTS: Dict[str, Dict[str, List[str]]] = {
    "畏寒": {"nature": ["阳虚", "寒"]},
    "怕冷": {"nature": ["阳虚", "寒"]},
    "肢冷": {"nature": ["阳虚"]},
    "手脚凉": {"nature": ["阳虚"]},
    "乏力": {"nature": ["气虚"]},
    "神疲": {"nature": ["气虚"]},
    "气短": {"nature": ["气虚"], "location": ["肺"]},
    "自汗": {"nature": ["气虚"]},
    "便溏": {"location": ["脾"], "nature": ["阳虚", "湿"]},
    "泄泻": {"location": ["脾"], "nature": ["湿"]},
    "五更泄": {"location": ["脾", "肾"], "nature": ["阳虚"]},
    "晨起泄泻": {"location": ["脾", "肾"], "nature": ["阳虚"]},
    "腰膝酸软": {"location": ["肾"], "nature": ["阴虚", "阳虚"]},
    "腰酸": {"location": ["肾"]},
    "夜尿": {"location": ["肾"], "nature": ["阳虚"]},
    "口干": {"nature": ["阴虚", "热"]},
    "盗汗": {"nature": ["阴虚"]},
    "潮热": {"nature": ["阴虚"]},
    "五心烦热": {"nature": ["阴虚"]},
    "头晕": {"nature": ["血虚", "阴虚"]},
    "心悸": {"location": ["心"], "nature": ["气虚", "血虚"]},
    "失眠": {"location": ["心"], "nature": ["血虚", "阴虚"]},
    "胁胀": {"location": ["肝"], "nature": ["气滞"]},
    "胸胁胀": {"location": ["肝"], "nature": ["气滞"]},
    "情志": {"location": ["肝"], "nature": ["气滞"]},
    "刺痛": {"nature": ["血瘀"]},
    "痛处固定": {"nature": ["血瘀"]},
    "痰多": {"nature": ["痰"], "location": ["肺", "脾"]},
    "咳嗽": {"location": ["肺"]},
    "身重": {"nature": ["湿"]},
    "口苦": {"location": ["胆", "肝"], "nature": ["热"]},
    "发热": {"nature": ["热"]},
    "咽痛": {"location": ["肺", "咽喉"], "nature": ["热"]},
    "便秘": {"nature": ["热", "燥"]},
    "腹胀": {"location": ["脾", "胃"], "nature": ["气滞", "食积"]},
    "纳差": {"location": ["脾", "胃"], "nature": ["气虚"]},
}
