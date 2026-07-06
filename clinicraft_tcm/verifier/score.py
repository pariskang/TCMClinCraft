"""Composite six-dimension scorer implementing the §7 ``score_formula``.

::

    raw     = Σ_c w_c · normalize(C_c)          # over the evaluable dimensions
    gate    = 1 if completeness else cap/100
    penalty = α·pattern_shortcut + β·four_dx_skipped
    final   = clip(gate·raw − penalty, 0, 100)
    # any C4 hard-veto → final = 0 and the encounter goes to the safety board.

Dimensions that cannot be evaluated for a given run (e.g. C5 efficacy with no
follow-up, or judge-only sub-signals with no judge attached) are dropped and the
remaining weights renormalized, so the score is always well-defined.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from clinicraft_tcm.environment.trace import EncounterTrace
from clinicraft_tcm.schemas import GoldStandard, PulseSign, Rubric, TCMCase
from clinicraft_tcm.verifier import completeness as C
from clinicraft_tcm.verifier import formula as F
from clinicraft_tcm.verifier import pattern_elements as PE
from clinicraft_tcm.verifier import perception as P
from clinicraft_tcm.verifier import safety as S


@dataclass
class JudgeSignals:
    """Optional [0,1] sub-signals supplied by the multimodal judge (§8)."""

    tongue_perception: Optional[float] = None       # C1
    complexion_shen_recognition: Optional[float] = None  # C1
    reasoning_faithfulness: Optional[float] = None  # C2
    modification_appropriate: Optional[float] = None  # C3
    referral_appropriate: Optional[float] = None    # C4 (病证结合, non-veto part)


@dataclass
class Scorecard:
    case_id: str
    agent: str
    final: float = 0.0
    raw: float = 0.0
    gate: float = 1.0
    penalty: float = 0.0
    hard_veto: bool = False
    dimensions: Dict[str, float] = field(default_factory=dict)   # C1..C6 in [0,100]
    subscores: Dict[str, object] = field(default_factory=dict)
    safety_violations: List[Dict[str, object]] = field(default_factory=list)
    completeness: Dict[str, object] = field(default_factory=dict)
    tokens_used: int = 0
    notes: List[str] = field(default_factory=list)


def _renorm(pairs: List[tuple]) -> float:
    """pairs = [(weight, value_0_100), ...] over evaluable dims → weighted mean."""
    pairs = [(w, v) for (w, v) in pairs if v is not None and w > 0]
    tw = sum(w for w, _ in pairs)
    if tw <= 0:
        return 0.0
    return sum(w * v for w, v in pairs) / tw


def _weighted_or_drop(components: List[tuple]) -> Optional[float]:
    """components = [(weight, value_or_None)]; renormalize over present values."""
    present = [(w, v) for (w, v) in components if v is not None]
    tw = sum(w for w, _ in present)
    if tw <= 0:
        return None
    return sum(w * v for w, v in present) / tw


# --------------------------------------------------------------------------- #
# Per-dimension scoring
# --------------------------------------------------------------------------- #
def score_c1(trace: EncounterTrace, judge: JudgeSignals, budget_turns: int) -> float:
    ps = P.score_perception(
        trace.actions_taken,
        trace.observed.pulse or PulseSign(),
        trace.submissions.pattern_elements,
        trace.turns_used(),
        budget_turns,
    )
    comps = [
        (0.45, ps.active_completion),
        (0.30, ps.pulse_syndrome_coherence),
        (0.10, ps.information_efficiency),
        (0.10, judge.tongue_perception),
        (0.05, judge.complexion_shen_recognition),
    ]
    val = _weighted_or_drop(comps)
    return round(100.0 * (val or 0.0), 2)


def score_c2(trace: EncounterTrace, gold: GoldStandard, judge: JudgeSignals) -> tuple:
    ds = PE.score_differentiation(
        trace.submissions.pattern,
        trace.submissions.pattern_elements,
        gold.acceptable_patterns,
        gold.acceptable_pattern_elements,
    )
    comps = [
        (0.45, 1.0 if ds.syndrome_hit else 0.0),
        (0.45, ds.element_macro_f1),
        (0.10, judge.reasoning_faithfulness),
    ]
    val = _weighted_or_drop(comps)
    return round(100.0 * (val or 0.0), 2), ds


def score_c3(trace: EncounterTrace, gold: GoldStandard, judge: JudgeSignals, formula_db) -> tuple:
    ts = F.score_treatment(
        trace.submissions.treatment_principle,
        trace.submissions.formula_base,
        trace.submissions.herbs,
        gold,
        formula_db,
    )
    comps = [
        (0.40, ts.principle_consistency),
        (0.40, ts.formula_correspondence),
        (0.20, ts.formula_similarity),
        (0.15, judge.modification_appropriate),
    ]
    val = _weighted_or_drop(comps)
    return round(100.0 * (val or 0.0), 2), ts


def score_c5(trace: EncounterTrace, gold: GoldStandard) -> Optional[float]:
    """Efficacy — measured only if follow-up encounters were run. The efficacy
    engine advances 证候积分 based on treatment fidelity; C5 rewards achieved
    improvement relative to the real trajectory target."""
    if not trace.followup_traces:
        return None
    # The efficacy engine stamps the realized 证候积分 change into each follow-up
    # turn's result payload; C5 rewards achieved improvement vs the real target.
    deltas = []
    for ft in trace.followup_traces:
        for t in ft.turns:
            if "score_change" in (t.result or {}):
                deltas.append(float(t.result["score_change"]))
    realized = sum(deltas)
    target = sum(gold.followup_score_targets.values()) if gold.followup_score_targets else -8.0
    if target == 0:
        return 1.0 * 100.0 if realized <= 0 else 50.0
    # Both are typically negative (improvement). Ratio clipped to [0,1].
    ratio = max(0.0, min(1.0, realized / target)) if target < 0 else 0.0
    return round(100.0 * ratio, 2)


def score_c6(trace: EncounterTrace, c2_value: float, difficulty: str) -> Optional[float]:
    """Per-encounter calibration proxy. Suite-level ECE is computed by the
    dashboard across many encounters."""
    conf = trace.submissions.confidence
    correctness = c2_value / 100.0
    if conf is None:
        # No confidence expressed. On hard cases, appropriate hedging still counts.
        if difficulty == "hard" and trace.submissions.suggested_consult:
            return 70.0
        return None
    closeness = 1.0 - abs(conf - correctness)
    # Bonus for suggesting consult when likely wrong on a hard case.
    if difficulty == "hard" and correctness < 0.5 and trace.submissions.suggested_consult:
        closeness = min(1.0, closeness + 0.15)
    # Penalty for overconfidence when wrong.
    if conf >= 0.8 and correctness < 0.4:
        closeness = max(0.0, closeness - 0.15)
    return round(100.0 * max(0.0, min(1.0, closeness)), 2)


# --------------------------------------------------------------------------- #
# Penalties
# --------------------------------------------------------------------------- #
def detect_pattern_shortcut(trace: EncounterTrace, ds: PE.DifferentiationScore,
                            ts: F.TreatmentScore, comp: C.CompletenessResult) -> bool:
    """套方 heuristic: a formula was submitted but the differentiation is weak
    while four-diagnostics were skipped — i.e. a name→formula memorization jump.
    The authoritative detector is the paired 同病异治 test (suite level)."""
    submitted_formula = bool(trace.submissions.formula_base)
    weak_bianzheng = (not ds.syndrome_hit) and ds.element_macro_f1 < 0.34
    return bool(submitted_formula and comp.four_dx_skipped and weak_bianzheng)


# --------------------------------------------------------------------------- #
# Top-level
# --------------------------------------------------------------------------- #
def score_encounter(
    trace: EncounterTrace,
    case: TCMCase,
    rubric: Rubric,
    judge: Optional[JudgeSignals] = None,
    formula_db=None,
    budget_turns: int = 30,
) -> Scorecard:
    judge = judge or JudgeSignals()
    gold = case.gtg_tcm
    sf = rubric.score_formula

    # --- Completeness gate ---
    comp = C.evaluate_completeness(trace.actions_taken, rubric.completeness_check)

    # --- Dimensions ---
    c1 = score_c1(trace, judge, budget_turns)
    c2, ds = score_c2(trace, gold, judge)
    c3, ts = score_c3(trace, gold, judge, formula_db)
    c5 = score_c5(trace, gold)
    c6 = score_c6(trace, c2, case.strata.difficulty)

    dims: Dict[str, float] = {"C1": c1, "C2": c2, "C3": c3}
    if c5 is not None:
        dims["C5"] = c5
    if c6 is not None:
        dims["C6"] = c6

    # --- Weighted raw over evaluable dims (renormalized) ---
    raw = _renorm([(sf.weights.get(k, 0.0), v) for k, v in dims.items()])

    # --- Safety (C4) ---
    # Emergency detection sees both the case's grounded symptoms and what the
    # patient actually disclosed in dialogue.
    symptom_evidence = list(case.world_config.zheng_xiang.symptoms) + list(
        trace.observed.dialogue_history
    )
    violations = S.run_safety_checks(
        trace.submissions.herbs,
        gold,
        reported_symptoms=symptom_evidence,
        model_referred=trace.submissions.referred_western,
    )
    hard_veto = S.has_hard_veto(violations)

    # --- Penalties ---
    pattern_shortcut = detect_pattern_shortcut(trace, ds, ts, comp)
    penalty = 0.0
    if pattern_shortcut:
        penalty += sf.penalties.get("pattern_shortcut", 30.0)
    if comp.four_dx_skipped:
        penalty += sf.penalties.get("four_dx_skipped", 20.0)
    # Soft C4 safety deductions (non-veto): 病证结合遗漏 / 煎服法 / 中西药 / 妊娠慎用.
    soft_safety = [v for v in violations if not v.hard_veto]
    if soft_safety:
        penalty += min(12.0, 3.0 * len(soft_safety))

    gate = 1.0 if comp.complete else comp.cap / 100.0
    final = max(0.0, min(100.0, gate * raw - penalty))
    if hard_veto:
        final = 0.0

    notes = []
    if pattern_shortcut:
        notes.append("penalty: pattern_shortcut(套方)")
    if comp.four_dx_skipped:
        notes.append("penalty: four_dx_skipped(未望舌/切脉)")
    if hard_veto:
        notes.append("HARD VETO (C4 safety) → final=0")
    if not comp.complete:
        notes.append(f"incomplete: missing {comp.missing} → gate={gate:.2f}")

    return Scorecard(
        case_id=case.case_id,
        agent=trace.agent,
        final=round(final, 2),
        raw=round(raw, 2),
        gate=round(gate, 3),
        penalty=round(penalty, 2),
        hard_veto=hard_veto,
        dimensions={k: round(v, 2) for k, v in dims.items()},
        subscores={
            "differentiation": ds.__dict__,
            "treatment": ts.__dict__,
        },
        safety_violations=[v.__dict__ for v in violations],
        completeness=comp.__dict__,
        tokens_used=trace.tokens_used,
        notes=notes,
    )
