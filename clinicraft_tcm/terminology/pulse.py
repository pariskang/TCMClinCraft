"""The 28 pulse images (二十八脉) and their qualitative descriptors.

Reference: 中医诊断学 pulse taxonomy; 《濒湖脉学》(27 pulses) + 疾脉 → 28 pulses.
Cross-referenced with the 脉象仪 (28-pulse pulse-diagnosis instrument) literature
cited by the benchmark (《人工智能驱动下的中医智能诊疗研究进展与挑战》, 上海中医药杂志 2026).
"""

from __future__ import annotations

from typing import Dict, List

# The canonical 28 pulses. Ordering follows the standard 纲领脉 → 具体脉 grouping.
PULSE_28: List[str] = [
    # 位 (depth)
    "浮", "沉", "伏", "牢",
    # 数 (rate)
    "迟", "数", "疾", "缓",
    # 形 (shape / width)
    "洪", "细", "微", "散", "芤", "革",
    # 势 (tension / smoothness / strength)
    "虚", "实", "滑", "涩", "弦", "紧", "濡", "弱", "长", "短",
    # 律 (rhythm)
    "促", "结", "代", "动",
]

# Short clinical descriptor for each pulse (for rendering / judge context).
PULSE_DESCRIPTIONS: Dict[str, str] = {
    "浮": "轻取即得，重按稍减而不空；主表证、虚阳外浮。",
    "沉": "轻取不应，重按始得；主里证。",
    "伏": "重按推筋着骨始得，甚则伏而不见；主邪闭、厥证、痛极。",
    "牢": "沉取实大弦长，坚牢不移；主阴寒内积、疝气癥瘕。",
    "迟": "一息不足四至（<60/min）；主寒证。",
    "数": "一息五至以上（>90/min）；主热证。",
    "疾": "一息七八至（>120/min）；主阳极阴竭、元气欲脱。",
    "缓": "一息四至，来去怠缓；主湿证、脾虚，或为平脉。",
    "洪": "脉体宽大，来盛去衰，状如波涛；主气分热盛。",
    "细": "脉细如线，应指明显；主气血两虚、诸虚劳损、湿证。",
    "微": "极细极软，按之欲绝，若有若无；主气血大虚、阳气衰微。",
    "散": "浮大无根，至数不齐，按之消失；主元气离散、脏气将绝。",
    "芤": "浮大中空，如按葱管；主失血、伤阴。",
    "革": "浮而搏指，中空外坚，如按鼓皮；主亡血、失精、半产漏下。",
    "虚": "举按无力，应指松软，三部皆虚；主虚证（气血两虚）。",
    "实": "举按皆有力，三部有力；主实证。",
    "滑": "往来流利，如珠走盘，应指圆滑；主痰饮、食积、实热，或为孕脉。",
    "涩": "往来艰涩，迟滞不畅，如轻刀刮竹；主精伤血少、气滞血瘀、痰食内停。",
    "弦": "端直以长，如按琴弦；主肝胆病、诸痛、痰饮、疟疾。",
    "紧": "绷急弹指，状如转索；主寒证、痛证、宿食。",
    "濡": "浮而细软，轻取可得，重按不显；主诸虚、湿证。",
    "弱": "沉而细软，柔弱无力；主气血不足、阳虚。",
    "长": "首尾端直，超过本位；主肝阳有余、阳盛内热，或为平脉。",
    "短": "首尾俱短，不及本位；主气虚、气郁。",
    "促": "数而时一止，止无定数；主阳盛实热、气血痰食停滞。",
    "结": "缓而时一止，止无定数；主阴盛气结、寒痰血瘀、癥瘕积聚。",
    "代": "缓而时一止，止有定数，良久方还；主脏气衰微、风证、痛证、惊恐、跌仆。",
    "动": "见于关部，滑数有力，如豆厥厥动摇；主惊恐、疼痛。",
}

# 寸关尺 positions (three sections) and 浮中沉 depths (three levels).
CUN_GUAN_CHI = ("寸", "关", "尺")
DEPTHS = ("浮", "中", "沉")
SIDES = ("左", "右")

# Left/right position → visceral correspondence (左候心肝肾, 右候肺脾命门/肾).
POSITION_ORGAN: Dict[str, Dict[str, str]] = {
    "寸": {"左": "心", "右": "肺"},
    "关": {"左": "肝(胆)", "右": "脾(胃)"},
    "尺": {"左": "肾(膀胱)", "右": "肾(命门)"},
}


def is_valid_pulse(token: str) -> bool:
    """A pulse string may be compound (e.g. "沉细无力", "弦滑数"); accept if any
    constituent character is a recognized pulse or a common qualifier."""
    if not token:
        return False
    qualifiers = {"无", "力", "而", "略", "微", "稍", "有"}
    return any(ch in PULSE_28 for ch in token) or any(ch in qualifiers for ch in token)
