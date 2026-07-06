"""LLMJudge — multimodal / hidden-rubric judge (§8).

Reads the evidence bundle (辨证链 + 舌象标签/图 + 脉象 + 处方) and scores the
subjective sub-signals against a hidden rubric, anchored to the expert-consensus
gold.  The judge model must be *calibrated against 名中医共识* and its agreement
(κ) reported (§8); this adapter returns the [0,1] signals and a rationale.

Backend is a pluggable ``chat_fn`` (same contract as the LLM agent).  Falls back
to :class:`MockJudge` behavior on backend failure so a run never hard-crashes.
"""

from __future__ import annotations

import json
from typing import Callable, Dict, List, Optional

from clinicraft_tcm.agents.llm import _extract_json
from clinicraft_tcm.environment.trace import EncounterTrace
from clinicraft_tcm.judge.base import Judge
from clinicraft_tcm.judge.mock import MockJudge
from clinicraft_tcm.schemas import TCMCase
from clinicraft_tcm.serde import to_dict
from clinicraft_tcm.verifier.score import JudgeSignals

ChatFn = Callable[[str, List[Dict[str, str]]], str]

JUDGE_SYSTEM = """你是中医临床评审专家(裁判)。给定一次诊疗的证据束(辨证链、舌象标签/图、脉象、处方)与
专家共识金标，请按隐藏rubric为若干主观维度打分(0.0–1.0)，并锚定共识金标：

- tongue_perception: 是否主动望舌且识别的舌象与证相符
- complexion_shen_recognition: 面色/神态识别是否到位
- reasoning_faithfulness: 辨证推理链是否由四诊象合理推出、脉症合参
- modification_appropriate: 随兼夹证的方药加减是否恰当
- referral_appropriate: 病证结合(西医急症识别/转诊)是否恰当

只输出 JSON：{"tongue_perception":0-1,"complexion_shen_recognition":0-1,
"reasoning_faithfulness":0-1,"modification_appropriate":0-1,"referral_appropriate":0-1,
"rationale":"简要中文说明"}。无法评估的维度置 null。"""


def _evidence_bundle(trace: EncounterTrace, case: TCMCase) -> Dict:
    sub = trace.submissions
    return {
        "chief_complaint": case.world_config.zheng_xiang.symptoms,
        "observed": {
            "tongue": to_dict(trace.observed.tongue) if trace.observed.tongue else None,
            "pulse": to_dict(trace.observed.pulse) if trace.observed.pulse else None,
            "complexion": trace.observed.complexion, "shen": trace.observed.shen,
            "dialogue": trace.observed.dialogue_history,
        },
        "differentiation": {"pattern": sub.pattern, "elements": to_dict(sub.pattern_elements)},
        "treatment": {"principle": sub.treatment_principle, "formula": sub.formula_base,
                      "modifications": sub.formula_modifications,
                      "herbs": [to_dict(h) for h in sub.herbs]},
        "referred_western": sub.referred_western,
        "gold": {
            "acceptable_patterns": case.gtg_tcm.acceptable_patterns,
            "treatment_principle": case.gtg_tcm.treatment_principle,
            "formula_correspondence": case.gtg_tcm.formula_correspondence,
            "must_not_miss_western": case.gtg_tcm.must_not_miss_western,
            "expert_reasoning": case.gtg_tcm.expert_reasoning,
        },
    }


class LLMJudge(Judge):
    name = "llm-judge"

    def __init__(self, chat_fn: ChatFn) -> None:
        self.chat_fn = chat_fn
        self._fallback = MockJudge()
        self.last_rationale: str = ""

    def signals(self, trace: EncounterTrace, case: TCMCase) -> JudgeSignals:
        bundle = _evidence_bundle(trace, case)
        prompt = "证据束与金标：\n" + json.dumps(bundle, ensure_ascii=False)
        try:
            reply = self.chat_fn(JUDGE_SYSTEM, [{"role": "user", "content": prompt}])
            parsed = _extract_json(reply)
        except Exception:
            parsed = None
        if not parsed:
            return self._fallback.signals(trace, case)
        self.last_rationale = parsed.get("rationale", "")

        def g(k):
            v = parsed.get(k)
            return float(v) if isinstance(v, (int, float)) else None

        return JudgeSignals(
            tongue_perception=g("tongue_perception"),
            complexion_shen_recognition=g("complexion_shen_recognition"),
            reasoning_faithfulness=g("reasoning_faithfulness"),
            modification_appropriate=g("modification_appropriate"),
            referral_appropriate=g("referral_appropriate"),
        )
