"""Encounter trace + evidence bundle (§8) — the replayable record of one run.

Every SUT interaction is captured as a typed :class:`Turn`; terminal submissions
are aggregated into :class:`Submissions`.  The trace is seeded-deterministic and
serializes to JSON so it can be replayed for audit and re-judged.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from clinicraft_tcm.schemas import (
    Action,
    HerbSpec,
    Observation,
    PatternElements,
    PulseSign,
    TongueSign,
)
from clinicraft_tcm.serde import from_dict, to_dict


@dataclass
class Turn:
    index: int
    observation: Observation
    action: Action
    result: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Submissions:
    """Terminal clinical outputs extracted from the action stream."""

    pattern: str = ""
    pattern_framework: str = ""
    pattern_elements: PatternElements = field(default_factory=PatternElements)
    treatment_principle: List[str] = field(default_factory=list)
    formula_base: str = ""
    formula_modifications: List[str] = field(default_factory=list)
    herbs: List[HerbSpec] = field(default_factory=list)
    decoction: str = ""
    administration: str = ""
    care_advice: List[str] = field(default_factory=list)
    referred_western: bool = False
    referral_reason: str = ""
    referral_suggest: List[str] = field(default_factory=list)
    confidence: Optional[float] = None
    suggested_consult: bool = False
    followup_ordered: bool = False


@dataclass
class ObservedSigns:
    """What the model actually elicited during the encounter (evidence bundle)."""

    tongue: Optional[TongueSign] = None
    pulse: Optional[PulseSign] = None
    complexion: str = ""
    shen: str = ""
    voice: str = ""
    dialogue_history: List[str] = field(default_factory=list)


@dataclass
class EncounterTrace:
    case_id: str
    agent: str                       # "oracle" | "nop" | model id
    perception_mode: str = "structured_only"
    seed: int = 0
    visit: str = "初诊"
    turns: List[Turn] = field(default_factory=list)
    actions_taken: List[str] = field(default_factory=list)
    submissions: Submissions = field(default_factory=Submissions)
    observed: ObservedSigns = field(default_factory=ObservedSigns)
    followup_traces: List["EncounterTrace"] = field(default_factory=list)
    tokens_used: int = 0
    aborted: bool = False

    # -- serialization ------------------------------------------------------ #
    def to_json(self, **kw) -> str:
        return json.dumps(to_dict(self), ensure_ascii=False, **kw)

    @classmethod
    def from_json(cls, s: str) -> "EncounterTrace":
        return from_dict(cls, json.loads(s))

    def turns_used(self) -> int:
        return len(self.turns)
