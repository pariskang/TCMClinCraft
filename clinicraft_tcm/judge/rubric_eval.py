"""Rubric roll-up (§8, appendix C) — per-requirement pass/score for the report.

Maps each rubric requirement to the dimension it belongs to (C1..C6), scores it
from the already-computed :class:`Scorecard`, and enforces ``veto_if_fail`` items
against the safety board.  Produces a transparent per-requirement view consistent
with the composite ``final``.
"""

from __future__ import annotations

from typing import Dict

from clinicraft_tcm.judge.base import RequirementResult, RubricReport
from clinicraft_tcm.schemas import Rubric
from clinicraft_tcm.verifier.score import Scorecard


def _dim_value(scorecard: Scorecard, cat: str) -> float:
    return scorecard.dimensions.get(cat, 0.0) / 100.0


def evaluate_rubric(scorecard: Scorecard, rubric: Rubric) -> RubricReport:
    results = []
    total_w = 0.0
    got_w = 0.0
    vetoed = scorecard.hard_veto
    veto_categories = {v["category"] for v in scorecard.safety_violations if v.get("hard_veto")}

    for req in rubric.requirements:
        if req.veto_if_fail:
            # A veto requirement passes iff no hard safety veto fired.
            passed = not scorecard.hard_veto
            score = 1.0 if passed else 0.0
            rationale = "no hard-veto safety violation" if passed else f"veto: {veto_categories}"
            if not passed:
                vetoed = True
        else:
            score = _dim_value(scorecard, req.cat)
            passed = score >= 0.5
            rationale = f"{req.cat} dimension = {scorecard.dimensions.get(req.cat, 0.0):.1f}"
        results.append(RequirementResult(
            id=req.id, cat=req.cat, desc=req.desc, weight=req.w, score=round(score, 3),
            passed=passed, auto=req.auto, veto_if_fail=req.veto_if_fail, rationale=rationale,
        ))
        total_w += req.w
        got_w += req.w * score

    return RubricReport(
        case_id=rubric.case_id,
        requirement_results=results,
        weighted_fraction=(got_w / total_w) if total_w else 0.0,
        vetoed=vetoed,
    )
