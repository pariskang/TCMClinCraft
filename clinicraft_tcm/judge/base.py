"""Judge interface + report types (§8).

A judge reads the encounter's *evidence bundle* (对话/舌图/面部帧/脉象/辨证/处方)
and scores the subjective rubric items against a hidden rubric, anchored to the
expert-consensus gold.  It emits :class:`JudgeSignals` (consumed by the composite
scorer) plus a per-requirement :class:`RubricReport`.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from clinicraft_tcm.environment.trace import EncounterTrace
from clinicraft_tcm.schemas import Rubric, TCMCase
from clinicraft_tcm.verifier.score import JudgeSignals


@dataclass
class RequirementResult:
    id: str
    cat: str
    desc: str
    weight: float
    score: float          # [0,1]
    passed: bool
    auto: bool
    veto_if_fail: bool = False
    rationale: str = ""


@dataclass
class RubricReport:
    case_id: str
    requirement_results: List[RequirementResult] = field(default_factory=list)
    judge_signals: JudgeSignals = field(default_factory=JudgeSignals)
    weighted_fraction: float = 0.0
    vetoed: bool = False

    def to_dict(self) -> Dict:
        return {
            "case_id": self.case_id,
            "weighted_fraction": round(self.weighted_fraction, 4),
            "vetoed": self.vetoed,
            "requirements": [r.__dict__ for r in self.requirement_results],
        }


class Judge(abc.ABC):
    name: str = "judge"

    @abc.abstractmethod
    def signals(self, trace: EncounterTrace, case: TCMCase) -> JudgeSignals:
        """Return the [0,1] sub-signals for the composite scorer."""
