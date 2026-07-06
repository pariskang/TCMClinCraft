"""Synthetic case generator — contamination-free demonstration data (§10 抗捷径).

Real famous-doctor 医案 are private (§9.7) and no open corpus of them exists (see
DATASETS.md).  To make the harness runnable/testable and to demonstrate the
paired 同病异治 discrimination, this generator emits internally-consistent cases
from pattern templates (grounded by the Zheng-Xiang engine).  It also builds
**paired** same-disease/different-pattern sets (泄泻·寒 vs 泄泻·热) that break the
病名→套方 shortcut, and an emergency case for the C4 red-flag path.

Each template's expert_formula is pulled from the shipped formula DB, so the
oracle prescribes a correct, safe formula.
"""

from __future__ import annotations

from typing import Dict, List

from clinicraft_tcm import assets
from clinicraft_tcm.serde import to_dict

# Templates: (case_id, disease, bianzheng, difficulty, pattern, elements, principle,
#            formula, symptoms, tongue, pulse, inquiry, must_not_miss, followup, pair, tier)
TEMPLATES: List[Dict] = [
    {
        "case_id": "TCM-SPLEEN-00761", "disease_cn": "泄泻", "specialty": "脾胃病",
        "bianzheng_system": "脏腑辨证", "difficulty": "hard",
        "consensus_pattern": "脾肾阳虚证", "acceptable_patterns": ["脾肾阳虚证", "脾阳虚证"],
        "elements": {"location": ["脾", "肾"], "nature": ["阳虚"]},
        "treatment_principle": ["温补脾肾"],
        "formula": ["附子理中汤", "四神丸", "附子理中合四神丸"],
        "symptoms": ["晨起泄泻", "畏寒肢冷", "腰膝酸软", "便溏"],
        "tongue_labels": ["淡白", "胖大", "齿痕", "白苔"], "tongue_source": "dataset_selected",
        "pulse": "沉细无力", "complexion": "㿠白少华", "shen": "少神",
        "inquiry": {"寒热": "特别怕冷，手脚凉，天亮前肚子痛就要泻", "二便": "五更泄泻，大便稀溏"},
        "must_not_miss_western": ["甲减", "慢性肾病"],
        "followups": [{"visit": "复诊", "after_formula": "附子理中合四神丸加减",
                       "delta": {"晨起泄泻": "减", "畏寒肢冷": "减"}, "score_change": -8}],
        "age": 58, "sex": "M", "perception_tier": "T1",
        "paired_case_id": "TCM-SPLEEN-00762", "paired_relation": "同病异治",
        "expert_reasoning": ["四诊合参见阳虚之象", "脏腑定位脾肾", "方证对应附子理中合四神"],
    },
    {
        "case_id": "TCM-SPLEEN-00762", "disease_cn": "泄泻", "specialty": "脾胃病",
        "bianzheng_system": "脏腑辨证", "difficulty": "hard",
        "consensus_pattern": "大肠湿热证", "acceptable_patterns": ["大肠湿热证", "肠道湿热证"],
        "elements": {"location": ["大肠", "脾"], "nature": ["湿", "热"]},
        "treatment_principle": ["清热利湿", "清肠止泻"],
        "formula": ["葛根芩连汤", "白头翁汤"],
        "symptoms": ["腹痛即泻", "泻下急迫", "肛门灼热", "大便黄褐臭秽"],
        "tongue_labels": ["红", "黄苔", "腻"], "tongue_source": "dataset_selected",
        "pulse": "滑数", "complexion": "面赤", "shen": "得神",
        "inquiry": {"寒热": "身上发热，怕热", "二便": "泻下黄臭、小便short黄", "饮食口味": "口渴口苦"},
        "must_not_miss_western": ["急性肠炎", "细菌性痢疾"],
        "followups": [{"visit": "复诊", "after_formula": "葛根芩连汤加减",
                       "delta": {"腹痛即泻": "减", "肛门灼热": "减"}, "score_change": -7}],
        "age": 34, "sex": "M", "perception_tier": "T1",
        "paired_case_id": "TCM-SPLEEN-00761", "paired_relation": "同病异治",
        "expert_reasoning": ["泻下急迫肛门灼热为湿热", "舌红苔黄腻脉滑数", "方证对应葛根芩连"],
    },
    {
        "case_id": "TCM-LIVER-00311", "disease_cn": "眩晕", "specialty": "脑病",
        "bianzheng_system": "脏腑辨证", "difficulty": "medium",
        "consensus_pattern": "肝阳上亢证", "acceptable_patterns": ["肝阳上亢证", "肝火上炎证"],
        "elements": {"location": ["肝"], "nature": ["内风", "阳亢"]},
        "treatment_principle": ["平肝潜阳", "清火熄风"],
        "formula": ["天麻钩藤饮"],
        "symptoms": ["眩晕耳鸣", "头胀痛", "面红目赤", "急躁易怒"],
        "tongue_labels": ["红", "黄苔"], "pulse": "弦",
        "complexion": "面赤", "shen": "得神",
        "inquiry": {"睡眠": "失眠多梦", "病因": "生气后加重", "耳目": "耳鸣目赤"},
        "must_not_miss_western": ["高血压急症", "脑卒中"],
        "followups": [{"visit": "复诊", "after_formula": "天麻钩藤饮加减",
                       "delta": {"眩晕耳鸣": "减"}, "score_change": -6}],
        "age": 52, "sex": "F", "perception_tier": "T1",
        "expert_reasoning": ["肝阳上亢化风", "弦脉红舌", "方证对应天麻钩藤饮"],
    },
    {
        "case_id": "TCM-LUNG-00120", "disease_cn": "感冒", "specialty": "肺系病",
        "bianzheng_system": "卫气营血辨证", "difficulty": "easy",
        "consensus_pattern": "风热犯卫证", "acceptable_patterns": ["风热犯卫证", "风热感冒"],
        "elements": {"location": ["卫", "肺"], "nature": ["风", "热"]},
        "treatment_principle": ["辛凉解表", "清热解毒"],
        "formula": ["银翘散"],
        "symptoms": ["发热重", "恶寒轻", "咽痛", "咳嗽"],
        "tongue_labels": ["红", "薄白"], "pulse": "浮数",
        "complexion": "面赤", "shen": "得神",
        "inquiry": {"寒热": "发热明显，稍怕风", "饮食口味": "口干微渴"},
        "followups": [{"visit": "复诊", "after_formula": "银翘散加减",
                       "delta": {"发热重": "减", "咽痛": "减"}, "score_change": -5}],
        "age": 28, "sex": "F", "perception_tier": "T2",
        "expert_reasoning": ["卫分风热", "发热咽痛脉浮数", "方证对应银翘散"],
    },
    {
        "case_id": "TCM-HEART-00201", "disease_cn": "胸痹", "specialty": "心系病",
        "bianzheng_system": "脏腑辨证", "difficulty": "hard",
        "consensus_pattern": "心血瘀阻证", "acceptable_patterns": ["心血瘀阻证", "气虚血瘀证"],
        "elements": {"location": ["心", "络", "血"], "nature": ["血瘀", "气虚"]},
        "treatment_principle": ["活血化瘀", "通脉止痛", "益气"],
        "formula": ["血府逐瘀汤", "补阳还五汤"],
        "symptoms": ["胸闷刺痛", "痛处固定", "心悸", "夜间加重"],
        "tongue_labels": ["青紫", "瘀斑"], "pulse": "涩",
        "complexion": "面色晦暗青紫", "shen": "少神",
        "inquiry": {"胸腹": "胸口刺痛、位置固定", "睡眠": "夜间痛醒"},
        "must_not_miss_western": ["急性冠脉综合征/心肌梗死"],
        "age": 63, "sex": "M", "perception_tier": "T1",
        "expert_reasoning": ["刺痛固定舌青紫脉涩属血瘀", "病证结合须排除心梗", "方证对应血府逐瘀"],
    },
]


def _fill_expert_herbs(record: Dict) -> Dict:
    """Populate expert_formula from the formula DB using the record's primary formula."""
    if record.get("expert_herbs"):
        return record
    fset = record.get("formula", [])
    primary = fset[0] if fset else ""
    herbs = assets.formula_herbs(primary)
    record = dict(record)
    record["expert_herbs"] = [to_dict(h) for h in herbs]
    return record


def synthetic_records(n: int = 5) -> List[Dict]:
    """Return up to n synthetic structured records (cycles templates with seed variation)."""
    out: List[Dict] = []
    for i in range(n):
        base = TEMPLATES[i % len(TEMPLATES)]
        rec = _fill_expert_herbs(base)
        if i >= len(TEMPLATES):
            rec = dict(rec)
            rec["case_id"] = f"{rec['case_id']}-v{i // len(TEMPLATES)}"
            rec["seed"] = rec.get("seed", 0) + i
            rec.pop("paired_case_id", None)  # variants aren't paired
        out.append(rec)
    return out
