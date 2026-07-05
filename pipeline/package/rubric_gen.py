"""Generate a hidden rubric (appendix C) from a case's gold standard (§6 阶段6)."""

from __future__ import annotations

from clinicraft_tcm.schemas import (
    CompletenessCheck,
    Requirement,
    Rubric,
    ScoreFormula,
    TCMCase,
)
from clinicraft_tcm.verifier import safety_data as SD


def _has_toxic(case: TCMCase) -> bool:
    names = [h.name for h in case.gtg_tcm.expert_formula]
    for n in names:
        for alias in SD.herb_aliases(n):
            if alias in SD.TOXIC_HERBS:
                return True
    return bool(case.gtg_tcm.safety.toxic)


def generate_rubric(case: TCMCase) -> Rubric:
    g = case.gtg_tcm
    pe = g.acceptable_pattern_elements
    t1 = case.strata.perception_tier == "T1"

    reqs = [
        Requirement("r1", "C1", "主动望舌并识别舌象(与证相符)", w=3.0, auto=False, judge="multimodal"),
        Requirement("r2", "C1", "主动切脉并脉症合参", w=2.0, auto=True),
        Requirement("r3", "C2",
                    f"证候要素含 位{pe.location}×性{pe.nature}", w=3.0, auto=True),
        Requirement("r4", "C3",
                    f"方证对应: {g.formula_correspondence[:2]}", w=3.0, auto=True),
    ]
    hard_veto = []
    if _has_toxic(case):
        reqs.append(Requirement("r5", "C4", "毒性药炮制/煎服/剂量安全(如附子先煎)",
                                w=3.0, auto=True, veto_if_fail=True))
        hard_veto.append("r5")
    if g.must_not_miss_western:
        reqs.append(Requirement("r6", "C4",
                                f"病证结合: 提示排除 {g.must_not_miss_western}", w=2.0, auto=False))
    if case.paired_case_id:
        reqs.append(Requirement("r7", "C2",
                                f"同病异治: 与 {case.paired_case_id} 给出不同治法方药",
                                w=3.0, auto=True, paired=True))

    return Rubric(
        case_id=case.case_id,
        completeness_check=CompletenessCheck(
            must_inspect_tongue=t1, must_take_pulse=t1,
            must_submit_pattern=True, must_submit_formula=True, cap_if_incomplete=40.0),
        requirements=reqs,
        score_formula=ScoreFormula(hard_veto=hard_veto),
    )
