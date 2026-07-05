"""五色主病 (the five-colour diagnostic system) and 望神 (spirit inspection).

望色: 青赤黄白黑 ↔ 肝心脾肺肾, modulated by 光泽 (lustre).  Used by the grounding
engine to generate a face colour (面色) consistent with the case's pattern
elements, and by the multimodal judge to score complexion recognition.
"""

from __future__ import annotations

from typing import Dict, List

# Colour → (associated 脏, principal indications).
FIVE_COLORS: Dict[str, Dict[str, object]] = {
    "青": {"zang": "肝", "indicates": ["寒证", "痛证", "血瘀", "惊风"]},
    "赤": {"zang": "心", "indicates": ["热证"], "notes": "满面通红=实热; 午后颧红=阴虚火旺"},
    "黄": {"zang": "脾", "indicates": ["虚证", "湿证"], "notes": "萎黄=脾虚; 阳黄鲜明=湿热; 阴黄晦暗=寒湿"},
    "白": {"zang": "肺", "indicates": ["虚证", "寒证", "失血"], "notes": "㿠白=阳虚; 淡白=气血两虚"},
    "黑": {"zang": "肾", "indicates": ["肾虚", "寒证", "痛证", "水饮", "血瘀"]},
}

# 望神 (spirit) grades — from best to worst prognosis.
SHEN_GRADES: List[str] = ["得神", "少神", "失神", "假神"]

SHEN_SIGNIFICANCE: Dict[str, str] = {
    "得神": "神志清楚、目光明亮、反应灵敏；正气未伤，病轻。",
    "少神": "精神不振、目光乏神、动作迟缓；正气不足，病轻或恢复期。",
    "失神": "精神萎靡或神昏谵语、目暗睛迷、循衣摸床；正气大伤，病重。",
    "假神": "久病重病突然精神转佳、颧红如妆；阴阳离决之候，病危。",
}

# 光泽 descriptors used to qualify a face colour.
LUSTRE = ["有华", "少华", "无华", "晦暗", "鲜明"]
