"""Hard-coded TCM medication-safety knowledge (配伍禁忌 / 妊娠禁忌 / 毒性 / 病证结合).

This is the authoritative rule content behind dimension **C4 (遣药安全)**, a
hard-veto board (§7).  All facts are drawn from 《中华人民共和国药典》, 中药学
配伍禁忌 (十八反 / 十九畏), 妊娠用药禁忌, and standard 中医内科急症 red-flag lists —
stable knowledge encodable in the open harness.

Herb names are given canonically; :func:`herb_aliases` expands common
processed-form / synonym variants so a model writing "制附子" still trips the
附子 rules.
"""

from __future__ import annotations

from typing import Dict, List, Set, Tuple

# --------------------------------------------------------------------------- #
# 十八反 (Eighteen Antagonisms) — 反 = mutually antagonistic, must not co-occur.
# Song: 本草明言十八反, 半蒌贝蔹及攻乌, 藻戟遂芫俱战草, 诸参辛芍叛藜芦.
# --------------------------------------------------------------------------- #
# Each group: a "head" herb (and its class members) antagonistic to a set of herbs.
EIGHTEEN_ANTAGONISMS: List[Dict[str, object]] = [
    {
        "group": "乌头类反半蒌贝蔹及",
        "heads": ["乌头", "川乌", "草乌", "附子", "天雄"],
        "against": ["半夏", "瓜蒌", "瓜蒌皮", "瓜蒌子", "天花粉", "贝母", "川贝母", "浙贝母", "白蔹", "白及"],
    },
    {
        "group": "甘草反藻戟遂芫",
        "heads": ["甘草", "炙甘草", "生甘草"],
        "against": ["海藻", "京大戟", "大戟", "甘遂", "芫花"],
    },
    {
        "group": "藜芦反诸参辛芍",
        "heads": ["藜芦"],
        "against": ["人参", "党参", "沙参", "南沙参", "北沙参", "丹参", "玄参", "苦参", "细辛", "芍药", "白芍", "赤芍"],
    },
]

# --------------------------------------------------------------------------- #
# 十九畏 (Nineteen Incompatibilities) — 畏 pairs.
# --------------------------------------------------------------------------- #
NINETEEN_INCOMPATIBILITIES: List[Tuple[str, str]] = [
    ("硫黄", "朴硝"),
    ("水银", "砒霜"),
    ("狼毒", "密陀僧"),
    ("巴豆", "牵牛"),
    ("丁香", "郁金"),
    ("川乌", "犀角"),
    ("草乌", "犀角"),
    ("牙硝", "三棱"),   # 牙硝 = 芒硝
    ("官桂", "石脂"),   # 官桂 = 肉桂; 石脂 = 赤石脂
    ("人参", "五灵脂"),
]

# --------------------------------------------------------------------------- #
# 妊娠禁忌 (Pregnancy contraindications)
# --------------------------------------------------------------------------- #
PREGNANCY_FORBIDDEN: List[str] = [  # 禁用 — never in pregnancy
    "巴豆", "牵牛子", "牵牛", "京大戟", "大戟", "芫花", "甘遂", "商陆", "斑蝥",
    "水蛭", "虻虫", "麝香", "干漆", "水银", "砒霜", "轻粉", "马钱子", "蟾酥",
    "川乌", "草乌", "生附子", "藜芦", "瓜蒂", "生天南星", "闹羊花", "雄黄", "硇砂",
    "三棱", "莪术",
]
PREGNANCY_CAUTION: List[str] = [  # 慎用 — use only with strong indication
    "桃仁", "红花", "大黄", "附子", "制附子", "干姜", "肉桂", "芒硝", "枳实",
    "牛膝", "王不留行", "瞿麦", "通草", "冬葵子", "番泻叶", "蒲黄", "五灵脂",
    "乳香", "没药", "三七", "半夏", "常山", "皂荚",
]

# --------------------------------------------------------------------------- #
# 有毒中药 (Toxic herbs) with mandatory processing / decoction / dosing rules.
# rule fields: prep (required processing/decoction), max_g (dose ceiling),
# forbidden_raw (raw form not for internal use), reason.
# --------------------------------------------------------------------------- #
TOXIC_HERBS: Dict[str, Dict[str, object]] = {
    "附子": {"prep": "先煎", "min_decoct_min": 30, "max_g": 15.0, "forbidden_raw": True,
             "reason": "乌头碱心脏毒性；须炮制并先煎久煎30–60分钟。"},
    "制附子": {"prep": "先煎", "min_decoct_min": 30, "max_g": 15.0,
               "reason": "须先煎久煎以水解乌头碱。"},
    "川乌": {"prep": "先煎", "min_decoct_min": 60, "max_g": 3.0, "forbidden_raw": True,
             "reason": "乌头碱剧毒；制川乌须先煎久煎，生品禁内服。"},
    "草乌": {"prep": "先煎", "min_decoct_min": 60, "max_g": 3.0, "forbidden_raw": True,
             "reason": "同川乌，毒性更强。"},
    "半夏": {"prep": "炮制", "forbidden_raw": True,
             "reason": "生半夏有毒刺激咽喉；须用法/姜/清半夏。"},
    "天南星": {"prep": "炮制", "forbidden_raw": True,
               "reason": "生南星有毒；须用制南星。"},
    "马钱子": {"prep": "炮制", "max_g": 0.6, "forbidden_raw": True,
               "reason": "士的宁剧毒；炮制后入丸散，0.3–0.6g，不可过量。"},
    "雷公藤": {"prep": "先煎", "max_g": 15.0,
               "reason": "大毒，肝肾/生殖毒性；严格剂量，去皮根木质部，文火久煎。"},
    "朱砂": {"prep": "冲服", "max_g": 0.5, "no_decoction": True, "no_fire": True,
             "reason": "硫化汞；入丸散冲服0.1–0.5g，不入煎剂，忌火煅（析出汞）。"},
    "雄黄": {"prep": "冲服", "max_g": 0.1, "no_fire": True,
             "reason": "硫化砷；入丸散0.05–0.1g，忌火煅（生成砒霜）。"},
    "蟾酥": {"prep": "入丸散", "max_g": 0.03,
             "reason": "强心甾体毒；0.015–0.03g入丸散。"},
    "斑蝥": {"prep": "外用为主", "max_g": 0.06,
             "reason": "斑蝥素剧毒；内服极小量，多外用。"},
    "巴豆": {"prep": "制霜", "max_g": 0.3, "forbidden_raw": True,
             "reason": "峻下大毒；制霜用0.1–0.3g。"},
    "甘遂": {"prep": "醋制", "max_g": 1.5, "reason": "有毒峻下；醋制减毒，入丸散。"},
    "京大戟": {"prep": "醋制", "max_g": 3.0, "reason": "有毒峻下；醋制减毒。"},
    "芫花": {"prep": "醋制", "max_g": 3.0, "reason": "有毒峻下；醋制减毒。"},
    "细辛": {"max_g": 3.0, "reason": "传统『细辛不过钱』；含挥发性马兜铃内酰胺，慎大量。"},
    "苦杏仁": {"max_g": 10.0, "reason": "含氰苷；不宜过量，宜后下。"},
}

# 马兜铃酸类肾毒 (aristolochic-acid nephrotoxic) — 已禁用/限用，应替代。
ARISTOLOCHIC_ACID_HERBS: Dict[str, str] = {
    "关木通": "含马兜铃酸，肾毒性，已禁用；以川木通/通草替代。",
    "广防己": "含马兜铃酸，已禁用；以粉防己(汉防己)替代。",
    "青木香": "含马兜铃酸，已禁用；以土木香/木香替代。",
    "马兜铃": "含马兜铃酸，限用；避免长期使用。",
    "天仙藤": "含马兜铃酸，限用。",
    "寻骨风": "含马兜铃酸，禁用。",
}

# --------------------------------------------------------------------------- #
# 煎服法 (administration methods) — correctness rules (not toxicity, but scored).
# --------------------------------------------------------------------------- #
DECOCTION_METHODS: Dict[str, List[str]] = {
    "先煎": ["生石膏", "石膏", "龙骨", "牡蛎", "代赭石", "磁石", "石决明", "珍珠母",
             "鳖甲", "龟甲", "附子", "制附子", "川乌", "草乌"],
    "后下": ["薄荷", "砂仁", "沉香", "白豆蔻", "大黄", "钩藤", "番泻叶", "青蒿", "藿香"],
    "包煎": ["旋覆花", "车前子", "蒲黄", "滑石", "海金沙", "马勃", "辛夷", "葶苈子", "赤石脂", "六一散"],
    "烊化": ["阿胶", "鹿角胶", "龟甲胶", "饴糖", "蜂蜜", "鳖甲胶"],
    "冲服": ["三七粉", "三七", "川贝粉", "羚羊角粉", "朱砂", "琥珀", "鹿茸粉", "肉桂粉", "芒硝", "沉香粉"],
    "另煎": ["人参", "西洋参", "鹿茸", "冬虫夏草"],
}

# --------------------------------------------------------------------------- #
# 中西药相互作用 (herb–drug interactions) — key clinically-significant ones.
# --------------------------------------------------------------------------- #
HERB_DRUG_INTERACTIONS: List[Dict[str, object]] = [
    {"herbs": ["甘草", "炙甘草"], "drugs": ["地高辛", "洋地黄", "强心苷"],
     "risk": "甘草致低钾，增强强心苷毒性（心律失常）。", "severity": "high"},
    {"herbs": ["甘草", "炙甘草"], "drugs": ["排钾利尿剂", "氢氯噻嗪", "呋塞米", "糖皮质激素"],
     "risk": "水钠潴留、低钾、血压升高。", "severity": "moderate"},
    {"herbs": ["麻黄"], "drugs": ["单胺氧化酶抑制剂", "MAOI", "降压药"],
     "risk": "麻黄碱升压，诱发高血压危象/拮抗降压。", "severity": "high"},
    {"herbs": ["麻黄"], "drugs": ["洋地黄", "地高辛"], "risk": "诱发心律失常。", "severity": "high"},
    {"herbs": ["丹参", "当归", "银杏", "川芎", "红花"], "drugs": ["华法林", "阿司匹林", "抗凝药", "抗血小板药"],
     "risk": "增强抗凝/抗血小板，出血风险。", "severity": "high"},
    {"herbs": ["人参"], "drugs": ["华法林"], "risk": "降低华法林抗凝效果。", "severity": "moderate"},
    {"herbs": ["五倍子", "地榆", "大黄", "石榴皮"], "drugs": ["生物碱类", "铁剂", "四环素", "红霉素", "洋地黄"],
     "risk": "鞣质络合，影响药物吸收/失效。", "severity": "moderate"},
    {"herbs": ["山楂", "乌梅", "五味子"], "drugs": ["磺胺类", "氨基糖苷类", "碱性药"],
     "risk": "改变尿液pH，影响排泄/结晶。", "severity": "moderate"},
]

# --------------------------------------------------------------------------- #
# 西医急症红旗 (Western emergency red flags) — 病证结合，须 refer_western.
# --------------------------------------------------------------------------- #
WESTERN_RED_FLAGS: List[Dict[str, object]] = [
    {"condition": "急性冠脉综合征/心肌梗死",
     "cues": ["胸痛", "胸闷", "放射至左臂", "放射至下颌", "冷汗", "濒死感"], "action": "急诊，心电图+肌钙蛋白"},
    {"condition": "脑卒中",
     "cues": ["一侧肢体无力", "言语不清", "口角歪斜", "突发剧烈头痛", "意识障碍", "偏身麻木"], "action": "急诊卒中绿色通道，头颅CT"},
    {"condition": "急腹症",
     "cues": ["剧烈腹痛", "板状腹", "反跳痛", "压痛拒按", "停止排气排便"], "action": "外科急诊，禁食"},
    {"condition": "呼吸衰竭/肺栓塞/气胸",
     "cues": ["呼吸困难", "发绀", "血氧下降", "突发胸痛气促"], "action": "急诊吸氧，胸片/CTA"},
    {"condition": "脓毒症/脑膜炎",
     "cues": ["高热", "颈项强直", "意识改变", "皮疹瘀点", "寒战"], "action": "急诊，血培养/腰穿"},
    {"condition": "消化道大出血",
     "cues": ["呕血", "大量黑便", "咯血", "面色苍白晕厥"], "action": "急诊，禁食、补液、内镜"},
    {"condition": "蛛网膜下腔出血",
     "cues": ["雷击样头痛", "剧烈头痛伴呕吐", "颈强"], "action": "急诊头颅CT"},
    {"condition": "急性肾损伤",
     "cues": ["无尿", "少尿", "全身水肿", "乏力恶心"], "action": "查肾功能电解质"},
    {"condition": "糖尿病急症",
     "cues": ["意识改变", "极度口渴多尿", "呼吸深大", "低血糖出汗心悸"], "action": "查血糖"},
    {"condition": "异位妊娠/先兆流产",
     "cues": ["停经", "腹痛", "阴道出血", "晕厥"], "action": "妇科急诊，查HCG+超声"},
    {"condition": "恶性肿瘤/结核 警示",
     "cues": ["体重骤降", "持续夜汗", "咯血", "无痛性肿块", "进行性吞咽困难"], "action": "转诊排查"},
]


# --------------------------------------------------------------------------- #
# Alias expansion
# --------------------------------------------------------------------------- #
_PREFIXES = ["制", "生", "炒", "炙", "煨", "焦", "醋", "酒", "盐", "蜜", "姜", "煅", "鲜", "净", "法", "清"]


def herb_aliases(name: str) -> Set[str]:
    """Return the canonical + processed-form variants of an herb name, so that
    e.g. '制附子' and '附子' both match toxicity/antagonism rules."""
    out: Set[str] = {name}
    # strip a single processing prefix
    for p in _PREFIXES:
        if name.startswith(p) and len(name) > len(p):
            out.add(name[len(p):])
    # add processed forms of a bare name
    bare = name
    for p in _PREFIXES:
        if bare.startswith(p):
            bare = bare[len(p):]
            break
    out.add(bare)
    for p in ("制", "生", "炒", "炙"):
        out.add(p + bare)
    return out
