"""Efficacy trajectory model (§4, C5) — the 复诊 (follow-up) closed loop.

Ground truth for efficacy is the real follow-up record (名医实际用方后的症状/舌/脉
变化 + 证候积分).  When the model's therapy is *证治相符* with the effective
prescription, the signs evolve toward the real improvement; when the therapy is
off, the pattern-transfer model maintains or worsens the signs.

Honest hedging (§4): the primary anchor is 方证对应 + 治法一致 + 安全; the efficacy
signal is *secondary* — real follow-up data is used when present, otherwise a
证候积分 transition model with an explicit ``uncertain`` flag.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from clinicraft_tcm.schemas import Followup, ZhengXiang


@dataclass
class EfficacyOutcome:
    realized_score_change: float          # negative = improvement
    target_score_change: float
    fidelity: float                       # [0,1] treatment fidelity used
    evolved_symptoms_delta: Dict[str, str] = field(default_factory=dict)
    uncertain: bool = False               # True when no real follow-up backs this
    note: str = ""


def evolve(
    followup: Followup,
    treatment_fidelity: float,
    has_real_trajectory: bool = True,
) -> EfficacyOutcome:
    """Given the real follow-up and the model's treatment fidelity, compute the
    realized 证候积分 change and symptom evolution.

    ``treatment_fidelity`` in [0,1] is typically C3/100 (方证对应 + 治法一致).
    """
    fidelity = max(0.0, min(1.0, treatment_fidelity))
    target = float(followup.score_change)  # e.g. -8 (improvement)

    # Realized change interpolates between "no benefit" (0) and the real target,
    # scaled by fidelity. Low fidelity can even worsen (small positive).
    if fidelity >= 0.5:
        realized = target * fidelity
    else:
        # Below the 证治相符 threshold: minimal benefit, risk of worsening.
        realized = target * fidelity * 0.5 + (0.5 - fidelity) * abs(target) * 0.5

    # Evolve symptom deltas: only realize the real improvements proportionally.
    evolved: Dict[str, str] = {}
    for sym, direction in (followup.delta or {}).items():
        if direction in ("减", "消") and fidelity >= 0.5:
            evolved[sym] = direction
        elif direction in ("减", "消"):
            evolved[sym] = "平"   # no improvement
        else:
            evolved[sym] = direction

    return EfficacyOutcome(
        realized_score_change=round(realized, 2),
        target_score_change=target,
        fidelity=round(fidelity, 3),
        evolved_symptoms_delta=evolved,
        uncertain=not has_real_trajectory,
        note="真实复诊轨迹" if has_real_trajectory else "证候积分转移模型(标注不确定)",
    )


def apply_to_signs(zx: ZhengXiang, outcome: EfficacyOutcome) -> ZhengXiang:
    """Return a follow-up ZhengXiang with symptoms updated per the outcome."""
    improved = {s for s, d in outcome.evolved_symptoms_delta.items() if d in ("减", "消")}
    new_symptoms = [s for s in zx.symptoms if s not in improved]
    return ZhengXiang(
        consensus_pattern=zx.consensus_pattern,
        pattern_elements=zx.pattern_elements,
        tongue=zx.tongue,
        pulse=zx.pulse,
        complexion=zx.complexion,
        shen=zx.shen,
        symptoms=new_symptoms,
    )
