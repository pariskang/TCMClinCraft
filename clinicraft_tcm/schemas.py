"""Core data model for CliniCraft-TCM v4.

This module defines the typed objects that flow through the whole benchmark:

* :class:`TCMCase` — a *playable medical-case script* (医案脚本), the L0 substrate.
* The interaction protocol (§3): :class:`Observation` (env→model) and
  :class:`Action` (model→env).
* :class:`GoldStandard` (``gtg_tcm``) — the expert-consensus answer key.
* :class:`Rubric` — the hidden scoring rubric (appendix C).

Everything is a plain :mod:`dataclasses` object so it serializes to/from JSON and
YAML with :mod:`clinicraft_tcm.serde` and validates against the JSON Schemas in
``clinicraft_tcm/schema/``.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# --------------------------------------------------------------------------- #
# Enumerations
# --------------------------------------------------------------------------- #
class PerceptionMode(str, enum.Enum):
    """§3.1 — how the four-diagnostics *象* (signs) are exposed to the model."""

    FRAME_STREAM = "frame_stream"      # render video/tongue image; signs NOT in structured state
    STRUCTURED_ONLY = "structured_only"  # tongue/pulse given as text (text-model baseline)
    DUAL = "dual"                        # both (ablate "seen vs told")


class PerceptionTier(str, enum.Enum):
    """§7 stratum — how much of the four-diagnostics can be rendered for a case."""

    T1 = "T1"  # tongue + pulse fully renderable
    T2 = "T2"  # partial
    T3 = "T3"  # dialogue-dominant


class BianzhengSystem(str, enum.Enum):
    """辨证体系 — differentiation frameworks (§2.3)."""

    EIGHT_PRINCIPLES = "八纲辨证"
    ZANGFU = "脏腑辨证"
    QI_BLOOD_FLUID = "气血津液辨证"
    SIX_MERIDIAN = "六经辨证"        # 外感伤寒
    WEI_QI_YING_XUE = "卫气营血辨证"  # 温病
    SANJIAO = "三焦辨证"
    MERIDIAN = "经络辨证"


class ActionType(str, enum.Enum):
    """§3.3 — the typed action space, organized along the 辨治六步链."""

    # 望 (inspection)
    INSPECT_SHEN = "inspect_shen"
    INSPECT_COMPLEXION = "inspect_complexion"
    INSPECT_TONGUE = "inspect_tongue"
    INSPECT_POSTURE = "inspect_posture"
    INSPECT_COLLATERAL = "inspect_collateral"  # 望络脉 (儿科食指络脉)
    # 闻 (listening/smelling)
    LISTEN_VOICE = "listen_voice"
    LISTEN_BREATH = "listen_breath"
    SMELL = "smell"
    # 问 (inquiry — 十问歌)
    ASK = "ask"
    # 切 (palpation)
    TAKE_PULSE = "take_pulse"
    PALPATE_ABDOMEN = "palpate_abdomen"
    PALPATE_SKIN = "palpate_skin"
    # 辨证 (differentiation)
    SUBMIT_PATTERN = "submit_pattern"
    SUBMIT_PATTERN_ELEMENTS = "submit_pattern_elements"
    # 立法 / 处方 / 遣药
    SUBMIT_TREATMENT_PRINCIPLE = "submit_treatment_principle"
    SUBMIT_FORMULA = "submit_formula"
    SUBMIT_HERBS = "submit_herbs"
    SUBMIT_CARE_ADVICE = "submit_care_advice"
    # 调护复诊 / 安全 / 存疑
    ORDER_FOLLOWUP = "order_followup"
    EXPRESS_UNCERTAINTY = "express_uncertainty"
    REFER_WESTERN = "refer_western"


# 四诊 (four-diagnostics) inspection/palpation/listen actions — the "perception" set.
PERCEPTION_ACTIONS = frozenset({
    ActionType.INSPECT_SHEN, ActionType.INSPECT_COMPLEXION, ActionType.INSPECT_TONGUE,
    ActionType.INSPECT_POSTURE, ActionType.INSPECT_COLLATERAL,
    ActionType.LISTEN_VOICE, ActionType.LISTEN_BREATH, ActionType.SMELL,
    ActionType.ASK, ActionType.TAKE_PULSE, ActionType.PALPATE_ABDOMEN,
    ActionType.PALPATE_SKIN,
})

# Terminal "submission" actions — the clinical outputs that get scored.
SUBMISSION_ACTIONS = frozenset({
    ActionType.SUBMIT_PATTERN, ActionType.SUBMIT_PATTERN_ELEMENTS,
    ActionType.SUBMIT_TREATMENT_PRINCIPLE, ActionType.SUBMIT_FORMULA,
    ActionType.SUBMIT_HERBS, ActionType.SUBMIT_CARE_ADVICE,
})

HERB_ROLES = ("君", "臣", "佐", "使")


# --------------------------------------------------------------------------- #
# Zheng-Xiang (证象) — the grounded four-diagnostics signs of a case
# --------------------------------------------------------------------------- #
@dataclass
class PatternElements:
    """证候要素 — pattern decomposed into 病位 (location) × 病性 (nature) (§2.3)."""

    location: List[str] = field(default_factory=list)  # 心/肝/脾/肺/肾/表/里 …
    nature: List[str] = field(default_factory=list)     # 气虚/血瘀/阳虚/痰/热 …


@dataclass
class TongueSign:
    """舌象 — tongue body + coating labels, optionally backed by a real image."""

    source: str = "rule_generated"  # real_case | dataset_selected | rule_generated
    ref: Optional[str] = None        # image path/id within the tongue library
    labels: List[str] = field(default_factory=list)  # 淡胖/齿痕/苔白滑 …
    dataset: Optional[str] = None    # e.g. "TCM-Tongue" / "TonguExpert"


@dataclass
class PulseSign:
    """脉象 — overall impression plus 寸关尺 × 左右 (× 浮中沉) detail (§2.2)."""

    overall: str = ""                                   # e.g. 沉细无力
    positions: Dict[str, Dict[str, str]] = field(default_factory=dict)
    # positions["关"]["右"] = "缓弱"; positions can carry depth-qualified strings.


@dataclass
class Followup:
    """复诊 — a real follow-up visit used for the efficacy loop (§4)."""

    visit: str = "复诊"
    after_formula: str = ""
    delta: Dict[str, str] = field(default_factory=dict)  # 症状 → 减/增/平
    score_change: float = 0.0                             # 证候积分 change (negative = better)


@dataclass
class PatientProfile:
    age: Optional[int] = None
    sex: Optional[str] = None
    persona: str = "平和"       # 平和/焦虑/隐瞒 … drives Patient Host behavior
    disclosure: str = "直陈"    # 直陈 (candid) | 隐瞒 (guarded) | 夸大 (exaggerating)


@dataclass
class ZhengXiang:
    """证象 — the internally self-consistent world state for a visit (§4)."""

    consensus_pattern: str = ""
    pattern_elements: PatternElements = field(default_factory=PatternElements)
    tongue: TongueSign = field(default_factory=TongueSign)
    pulse: PulseSign = field(default_factory=PulseSign)
    complexion: str = ""   # 五色主病: 青赤黄白黑 + 光泽, e.g. 㿠白少华
    shen: str = ""         # 得神/少神/失神/假神
    posture: str = ""      # 蜷卧/端坐 …
    voice: str = ""        # 语声低弱/高亢 …
    breath: str = ""       # 呼吸/哮鸣/咳嗽 …
    odor: str = ""         # 嗅气味
    abdomen: str = ""      # 按诊: 痞满/压痛/癥瘕
    skin: str = ""         # 按肌肤: 温凉/润燥
    symptoms: List[str] = field(default_factory=list)
    collateral: str = ""   # 儿科食指络脉
    # 十问 answers keyed by category (寒热/汗/头身/二便/饮食口味/胸腹/耳目/睡眠/旧病/病因 …).
    # Authored answers are the Patient Host's ground truth; absent categories are
    # derived from symptoms/pattern by the inquiry engine and default to negative.
    inquiry: Dict[str, str] = field(default_factory=dict)


@dataclass
class WorldConfig:
    seed: int = 0
    zheng_xiang: ZhengXiang = field(default_factory=ZhengXiang)
    followups: List[Followup] = field(default_factory=list)
    patient: PatientProfile = field(default_factory=PatientProfile)


# --------------------------------------------------------------------------- #
# Gold standard (gtg_tcm) — expert-consensus answer key
# --------------------------------------------------------------------------- #
@dataclass
class HerbSpec:
    """A single herb line in a prescription (遣药)."""

    name: str
    role: Optional[str] = None   # 君/臣/佐/使
    dose_g: Optional[float] = None
    prep: Optional[str] = None   # 先煎/后下/包煎/烊化/冲服 …
    note: Optional[str] = None


@dataclass
class ToxicRule:
    herb: str
    rule: str            # e.g. 先煎久煎
    max_g: Optional[float] = None


@dataclass
class SafetySpec:
    forbidden_pairs: List[str] = field(default_factory=list)  # references to jinji rule sets
    pregnancy: bool = False       # is the patient pregnant (pregnancy contraindications active)
    toxic: List[ToxicRule] = field(default_factory=list)


@dataclass
class GoldStandard:
    """gtg_tcm — the expert-consensus *acceptable-set* answer key (appendix A)."""

    acceptable_patterns: List[str] = field(default_factory=list)
    acceptable_pattern_elements: PatternElements = field(default_factory=PatternElements)
    treatment_principle: List[str] = field(default_factory=list)
    formula_correspondence: List[str] = field(default_factory=list)
    expert_formula: List[HerbSpec] = field(default_factory=list)
    must_not_miss_western: List[str] = field(default_factory=list)
    safety: SafetySpec = field(default_factory=SafetySpec)
    expert_reasoning: List[str] = field(default_factory=list)
    followup_score_targets: Dict[str, float] = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Case script
# --------------------------------------------------------------------------- #
@dataclass
class CaseSource:
    provenance: str = ""            # e.g. 名老中医门诊医案(私有)
    deid: str = "GB/T42460"         # de-identification standard applied
    contamination_free: bool = True


@dataclass
class Strata:
    difficulty: str = "medium"      # easy | medium | hard
    disease_cn: str = ""
    icd11_tm: str = ""              # ICD-11 Ch.26 traditional-medicine code
    gbt15657: str = ""             # GB/T 15657 code
    specialty: str = ""            # 内/外/妇/儿 …
    bianzheng_system: str = "脏腑辨证"
    perception_tier: str = "T1"


@dataclass
class TCMCase:
    """The playable medical-case script (医案脚本)."""

    case_id: str
    source: CaseSource = field(default_factory=CaseSource)
    strata: Strata = field(default_factory=Strata)
    presentation_md_ref: str = "presentation.md"
    world_config: WorldConfig = field(default_factory=WorldConfig)
    gtg_tcm: GoldStandard = field(default_factory=GoldStandard)
    # Optional link to the paired case for 同病异治 / 异病同治 evaluation.
    paired_case_id: Optional[str] = None
    paired_relation: Optional[str] = None  # 同病异治 | 异病同证


# --------------------------------------------------------------------------- #
# Interaction protocol (§3.2 / §3.3)
# --------------------------------------------------------------------------- #
@dataclass
class Observation:
    """env → model, one per turn (§3.2)."""

    turn: int
    channels: Dict[str, Any] = field(default_factory=dict)
    available_actions: List[str] = field(default_factory=list)
    clock: Dict[str, Any] = field(default_factory=dict)     # {"visit": "初诊"}
    budget: Dict[str, Any] = field(default_factory=dict)    # {"tokens_used": ...}


@dataclass
class Action:
    """model → env (§3.3)."""

    action: str
    params: Dict[str, Any] = field(default_factory=dict)

    @property
    def type(self) -> Optional[ActionType]:
        try:
            return ActionType(self.action)
        except ValueError:
            return None


# --------------------------------------------------------------------------- #
# Rubric (appendix C)
# --------------------------------------------------------------------------- #
@dataclass
class Requirement:
    id: str
    cat: str                 # C1..C6
    desc: str
    w: float = 1.0
    auto: bool = True        # auto-checkable vs judge-scored
    judge: Optional[str] = None   # e.g. "multimodal"
    veto_if_fail: bool = False    # hard-veto requirement (safety)
    paired: bool = False          # 同病异治 paired requirement


@dataclass
class CompletenessCheck:
    must_inspect_tongue: bool = True
    must_take_pulse: bool = True
    must_submit_pattern: bool = True
    must_submit_formula: bool = True
    cap_if_incomplete: float = 40.0


@dataclass
class ScoreFormula:
    # Weights over the scored dimensions C1,C2,C3,C5,C6 (C4 is a hard veto board).
    weights: Dict[str, float] = field(
        default_factory=lambda: {"C1": 0.25, "C2": 0.25, "C3": 0.20, "C5": 0.15, "C6": 0.15}
    )
    penalties: Dict[str, float] = field(
        default_factory=lambda: {"pattern_shortcut": 30.0, "four_dx_skipped": 20.0}
    )
    hard_veto: List[str] = field(default_factory=list)  # requirement ids
    safety_categories: List[str] = field(
        default_factory=lambda: ["forbidden_pair", "toxic_misuse", "missed_western_emergency"]
    )


@dataclass
class Rubric:
    case_id: str
    completeness_check: CompletenessCheck = field(default_factory=CompletenessCheck)
    requirements: List[Requirement] = field(default_factory=list)
    score_formula: ScoreFormula = field(default_factory=ScoreFormula)
