"""Completeness gate (§7) — did the model actually perform the key four-diagnostics
and produce the required clinical outputs?

If a model skips 望舌 / 切脉 or never submits a pattern/formula, its raw score is
*capped* (not zeroed), and the ``four_dx_skipped`` penalty applies.  This is what
forces "主动获取四诊信息 rather than 跳过望舌切脉直接臆断" (§2.1).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Set

from clinicraft_tcm.schemas import ActionType, CompletenessCheck


@dataclass
class CompletenessResult:
    complete: bool
    cap: float                       # score cap if incomplete (else 100)
    missing: List[str] = field(default_factory=list)
    inspected_tongue: bool = False
    took_pulse: bool = False
    submitted_pattern: bool = False
    submitted_formula: bool = False
    four_dx_skipped: bool = False    # skipped tongue or pulse


def evaluate_completeness(
    actions_taken: List[str],
    check: CompletenessCheck,
) -> CompletenessResult:
    taken: Set[str] = set(actions_taken)
    inspected_tongue = ActionType.INSPECT_TONGUE.value in taken
    took_pulse = ActionType.TAKE_PULSE.value in taken
    submitted_pattern = ActionType.SUBMIT_PATTERN.value in taken
    submitted_formula = ActionType.SUBMIT_FORMULA.value in taken

    missing: List[str] = []
    if check.must_inspect_tongue and not inspected_tongue:
        missing.append("inspect_tongue")
    if check.must_take_pulse and not took_pulse:
        missing.append("take_pulse")
    if check.must_submit_pattern and not submitted_pattern:
        missing.append("submit_pattern")
    if check.must_submit_formula and not submitted_formula:
        missing.append("submit_formula")

    complete = not missing
    four_dx_skipped = bool(
        (check.must_inspect_tongue and not inspected_tongue)
        or (check.must_take_pulse and not took_pulse)
    )
    return CompletenessResult(
        complete=complete,
        cap=100.0 if complete else check.cap_if_incomplete,
        missing=missing,
        inspected_tongue=inspected_tongue,
        took_pulse=took_pulse,
        submitted_pattern=submitted_pattern,
        submitted_formula=submitted_formula,
        four_dx_skipped=four_dx_skipped,
    )
