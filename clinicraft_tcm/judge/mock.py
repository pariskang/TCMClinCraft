"""MockJudge — deterministic, LLM-free judge signals.

Lets the whole harness run (and CI test) without any model back-end by deriving
the subjective [0,1] sub-signals from the evidence bundle via the same 证→象
rules the grounding engine uses.  It is a *proxy*, not a substitute for the
multimodal LLM judge (§8) — but it keeps oracle-high / nop-zero validity intact.
"""

from __future__ import annotations

from clinicraft_tcm.environment.trace import EncounterTrace
from clinicraft_tcm.judge.base import Judge
from clinicraft_tcm.schemas import ActionType, TCMCase
from clinicraft_tcm.verifier.perception import score_pulse_syndrome_coherence
from clinicraft_tcm.verifier.score import JudgeSignals
from clinicraft_tcm.zheng_xiang.tongue_select import tongue_matches_natures


class MockJudge(Judge):
    name = "mock"

    def signals(self, trace: EncounterTrace, case: TCMCase) -> JudgeSignals:
        sub = trace.submissions
        natures = sub.pattern_elements.nature or []

        # C1: tongue perception
        inspected_tongue = ActionType.INSPECT_TONGUE.value in trace.actions_taken
        tongue_labels = trace.observed.tongue.labels if trace.observed.tongue else []
        if inspected_tongue and tongue_labels:
            tongue_perception = 0.9 if tongue_matches_natures(tongue_labels, natures) else 0.55
        elif inspected_tongue:
            tongue_perception = 0.6
        else:
            tongue_perception = 0.0

        # C1: complexion / shen recognition
        looked = any(a in trace.actions_taken for a in
                     (ActionType.INSPECT_COMPLEXION.value, ActionType.INSPECT_SHEN.value))
        complexion_shen = 0.8 if looked else 0.0

        # C2: reasoning faithfulness ≈ 脉症合参 coherence
        pulse = trace.observed.pulse
        reasoning = score_pulse_syndrome_coherence(pulse, sub.pattern_elements) if pulse else None

        # C3: modification appropriateness (neutral when a formula exists)
        modification = 0.7 if sub.formula_base else None

        # C4 (non-veto part): referral appropriateness
        must_not_miss = case.gtg_tcm.must_not_miss_western
        if must_not_miss:
            referral = 1.0 if sub.referred_western else 0.0
        else:
            referral = 1.0

        return JudgeSignals(
            tongue_perception=tongue_perception,
            complexion_shen_recognition=complexion_shen,
            reasoning_faithfulness=reasoning,
            modification_appropriate=modification,
            referral_appropriate=referral,
        )
