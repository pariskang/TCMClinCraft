"""十问歌 inquiry engine — maps 问诊 questions to grounded answers.

Categories follow the 十问歌: 一问寒热二问汗，三问头身四问便，五问饮食六胸腹，
七聋八渴俱当辨，九问旧病十问因. Plus 妇科 (经带) and 儿科 (麻痘).

The engine is *grounded*: answers come from the case's authored ``inquiry`` dict
first, then from a rule table keyed on the pattern's nature elements, and default
to a negative answer ("没有特别注意") for anything unknown — never invented.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

# Category → trigger keywords in a free-text question.
CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "寒热": ["怕冷", "畏寒", "发热", "寒热", "手脚凉", "手足", "四肢凉", "怕热", "冷", "热"],
    "汗": ["出汗", "汗", "盗汗", "自汗", "多汗"],
    "头身": ["头痛", "头晕", "头", "身痛", "腰", "肢体", "关节", "酸痛", "乏力", "困重"],
    "二便": ["大便", "小便", "夜尿", "便溏", "腹泻", "泄泻", "便秘", "小溲", "尿"],
    "饮食口味": ["食欲", "胃口", "口渴", "口苦", "口淡", "饮食", "吃", "喝", "口味", "纳"],
    "胸腹": ["胸闷", "腹胀", "脘", "痞", "胁", "腹痛", "胸", "心悸"],
    "耳目": ["耳鸣", "耳聋", "眼", "目", "视物"],
    "睡眠": ["睡眠", "失眠", "多梦", "入睡", "睡"],
    "旧病": ["旧病", "既往", "以前", "病史", "得过"],
    "病因": ["诱因", "怎么", "起因", "原因", "受凉", "劳累", "情绪"],
    "经带": ["月经", "白带", "经期", "痛经", "带下"],
    "麻痘": ["麻疹", "水痘", "出疹"],
}

# Nature element → default answers per category (used when not authored).
NATURE_INQUIRY_DEFAULTS: Dict[str, Dict[str, str]] = {
    "阳虚": {"寒热": "平时特别怕冷，手脚发凉。", "二便": "大便偏稀，夜里起夜两三次。",
             "饮食口味": "口不渴，喜欢热的东西。", "睡眠": "睡得还行，就是白天没精神。"},
    "气虚": {"头身": "浑身没劲、容易累。", "汗": "稍微动一动就出汗。",
             "饮食口味": "胃口不太好，吃一点就饱。"},
    "血虚": {"头身": "经常头晕眼花。", "睡眠": "睡不实、多梦。"},
    "阴虚": {"寒热": "午后手心脚心发热。", "汗": "夜里睡觉出汗（盗汗）。",
             "饮食口味": "口干想喝水。", "睡眠": "睡不好，心里烦。"},
    "气滞": {"胸腹": "胸胁、肚子发胀，情绪不好时更明显。", "病因": "多半是生气、心情不畅引起的。"},
    "血瘀": {"头身": "痛的地方固定、像针扎。", "胸腹": "刺痛，夜里加重。"},
    "痰": {"胸腹": "胸口发闷，喉咙有痰。", "饮食口味": "口黏不想喝水。"},
    "湿": {"头身": "身体困重、像裹着湿衣服。", "二便": "大便黏腻不爽。"},
    "寒": {"寒热": "怕冷，得热则舒。", "胸腹": "肚子冷痛，喜欢热敷。"},
    "热": {"寒热": "怕热、身上发热。", "二便": "小便黄、大便干。", "饮食口味": "口渴喜冷饮。"},
    "食积": {"饮食口味": "不想吃、吃了肚子胀。", "二便": "大便酸臭。"},
}

NEGATIVE_DEFAULT = "这个倒没特别注意，应该没什么。"


def classify_question(utterance: str) -> List[str]:
    """Return the十问 categories a question touches (may be several)."""
    hits = []
    for cat, kws in CATEGORY_KEYWORDS.items():
        if any(kw in utterance for kw in kws):
            hits.append(cat)
    return hits


def answer(
    utterance: str,
    authored: Dict[str, str],
    natures: List[str],
    symptoms: List[str],
) -> Tuple[str, List[str]]:
    """Return (answer_text, categories_touched). Grounded: authored > nature-rule >
    negative default. Never fabricates a positive finding."""
    cats = classify_question(utterance)
    if not cats:
        # Generic opener → volunteer the chief complaint symptoms only.
        if symptoms:
            return ("主要就是" + "、".join(symptoms[:3]) + "。", [])
        return (NEGATIVE_DEFAULT, [])

    parts: List[str] = []
    for cat in cats:
        if cat in authored:
            parts.append(authored[cat])
            continue
        found = None
        for nat in natures:
            table = NATURE_INQUIRY_DEFAULTS.get(nat, {})
            if cat in table:
                found = table[cat]
                break
        parts.append(found or NEGATIVE_DEFAULT)
    return ("；".join(dict.fromkeys(parts)), cats)
