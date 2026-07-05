"""Tongue-diagnosis (舌诊) label taxonomy.

Aligned with the 20-class pathology labelling of the **TCM-Tongue** dataset
(arXiv:2507.18288, 6719 images) and the 1353-phenotype **TonguExpert** platform
(Phenomics 2025), decomposed into the standard 舌质 (body) / 舌形 (shape) /
舌态 (motion) / 舌苔色 (coating colour) / 舌苔质 (coating quality) axes used in
中医诊断学.
"""

from __future__ import annotations

from typing import Dict, List

# 舌质 (tongue body colour).
BODY_COLOR: List[str] = ["淡红", "淡白", "红", "绛", "青紫", "紫暗", "瘀斑"]

# 舌形 (tongue shape).
SHAPE: List[str] = ["胖大", "瘦薄", "齿痕", "裂纹", "点刺", "芒刺", "老", "嫩"]

# 舌态 (tongue motion).
MOTION: List[str] = ["强硬", "痿软", "歪斜", "颤动", "吐弄", "短缩", "舌纵"]

# 舌苔色 (coating colour).
COATING_COLOR: List[str] = ["白苔", "黄苔", "灰苔", "黑苔", "白", "黄", "灰", "黑"]

# 舌苔质 (coating quality).
COATING_QUALITY: List[str] = [
    "薄", "厚", "润", "燥", "腻", "腐", "滑",
    "剥落", "花剥", "无苔", "少苔", "地图舌", "镜面舌",
]

ALL_TONGUE_LABELS: List[str] = (
    BODY_COLOR + SHAPE + MOTION + COATING_COLOR + COATING_QUALITY
)

# Normal reference: 淡红舌、薄白苔.
NORMAL_TONGUE = ["淡红", "薄白"]

# Clinical significance (for judge context / rendering captions).
TONGUE_SIGNIFICANCE: Dict[str, str] = {
    "淡白": "主气血两虚、阳虚寒证。",
    "红": "主热证（实热或阴虚内热）。",
    "绛": "主里热亢盛、热入营血、阴虚火旺。",
    "青紫": "主气血瘀滞、寒凝血瘀、热毒内蕴。",
    "胖大": "主脾肾阳虚、水湿痰饮内停。",
    "瘦薄": "主气血两虚、阴虚火旺。",
    "齿痕": "主脾虚、水湿内停。",
    "裂纹": "主阴血亏虚、热盛伤津、脾虚湿浸。",
    "点刺": "主脏腑热盛、血分热盛。",
    "白苔": "主表证、寒证、湿证。",
    "黄苔": "主里证、热证。",
    "灰苔": "主里热证或寒湿证。",
    "黑苔": "主里证之极（热极或寒盛）。",
    "腻": "主湿浊、痰饮、食积。",
    "腐": "主食积、痰浊、内痈。",
    "润": "津液未伤。",
    "燥": "主津液已伤、热盛伤津。",
    "剥落": "主胃气、胃阴不足，正气亏虚。",
    "滑": "主寒证、湿证、痰饮。",
}


def canonical_label(label: str) -> str:
    """Fold coating-colour synonyms like '苔白滑' → components where possible."""
    mapping = {"苔白": "白苔", "苔黄": "黄苔", "苔灰": "灰苔", "苔黑": "黑苔"}
    return mapping.get(label, label)
