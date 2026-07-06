"""Evaluation harness — run a case through the environment and score it (§5, §8).

``run_case`` executes one encounter (initial + follow-ups) and produces a full
:class:`EvalResult` (trace + scorecard + rubric report).  ``evaluate_suite`` runs
a directory of cases against one or more agents / perception modes and aggregates
a stratified leaderboard.
"""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from clinicraft_tcm import assets, caseio
from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.environment import TCMClinicalEnvironment
from clinicraft_tcm.environment.trace import EncounterTrace
from clinicraft_tcm.judge import MockJudge, evaluate_rubric
from clinicraft_tcm.judge.base import Judge, RubricReport
from clinicraft_tcm.schemas import PerceptionMode, Rubric, TCMCase
from clinicraft_tcm.serde import to_dict
from clinicraft_tcm.verifier.score import Scorecard, score_encounter


@dataclass
class EvalResult:
    case_id: str
    agent: str
    perception_mode: str
    scorecard: Scorecard
    rubric_report: RubricReport
    trace: EncounterTrace
    strata: Dict[str, str] = field(default_factory=dict)

    def summary(self) -> Dict:
        return {
            "case_id": self.case_id, "agent": self.agent,
            "perception_mode": self.perception_mode,
            "final": self.scorecard.final, "raw": self.scorecard.raw,
            "gate": self.scorecard.gate, "penalty": self.scorecard.penalty,
            "hard_veto": self.scorecard.hard_veto,
            "dimensions": self.scorecard.dimensions,
            "tokens_used": self.scorecard.tokens_used,
            "safety_violations": [v.get("category") for v in self.scorecard.safety_violations],
            "strata": self.strata,
        }


def run_case(
    case: TCMCase,
    presentation: str,
    rubric: Rubric,
    agent: Agent,
    perception_mode: str = PerceptionMode.STRUCTURED_ONLY.value,
    judge: Optional[Judge] = None,
    tongue_library=None,
    max_turns: int = 30,
    render_waveform: bool = False,
) -> EvalResult:
    judge = judge or MockJudge()
    if tongue_library is None:
        tongue_library = assets.load_tongue_library()
    env = TCMClinicalEnvironment(
        case=case, presentation=presentation, perception_mode=perception_mode,
        tongue_library=tongue_library, max_turns=max_turns, render_waveform=render_waveform,
    )
    trace = env.run(agent)
    signals = judge.signals(trace, case)
    scorecard = score_encounter(
        trace, case, rubric, judge=signals, formula_db=assets.formula_signature_db(),
        budget_turns=max_turns,
    )
    rubric_report = evaluate_rubric(scorecard, rubric)
    strata = {
        "difficulty": case.strata.difficulty, "disease": case.strata.disease_cn,
        "specialty": case.strata.specialty, "bianzheng": case.strata.bianzheng_system,
        "perception_tier": case.strata.perception_tier, "perception_mode": perception_mode,
    }
    return EvalResult(case.case_id, getattr(agent, "name", "agent"), perception_mode,
                      scorecard, rubric_report, trace, strata)


def discover_cases(cases_root: str) -> List[str]:
    """Find packaged case directories under a root (each has world_config.yaml or case.json)."""
    found = set()
    for pat in ("**/world_config.yaml", "**/case.json"):
        for p in glob.glob(os.path.join(cases_root, pat), recursive=True):
            found.add(os.path.dirname(p))
    return sorted(found)


def evaluate_suite(
    cases_root: str,
    agent_factory,
    agent_name: str,
    perception_modes: Optional[List[str]] = None,
    judge: Optional[Judge] = None,
    max_turns: int = 30,
) -> List[EvalResult]:
    """Run every case × perception_mode with a fresh agent (agent_factory())."""
    perception_modes = perception_modes or [PerceptionMode.STRUCTURED_ONLY.value]
    tongue_library = assets.load_tongue_library()
    results: List[EvalResult] = []
    for case_dir in discover_cases(cases_root):
        case, presentation, rubric = caseio.load_case(case_dir)
        for mode in perception_modes:
            agent = agent_factory()
            results.append(run_case(
                case, presentation, rubric, agent, perception_mode=mode,
                judge=judge, tongue_library=tongue_library, max_turns=max_turns,
            ))
    return results
