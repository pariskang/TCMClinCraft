"""Oracle agent (§8) — replays the expert-consensus gold standard.

This is the *upper-bound* anchor: it performs the full four-diagnostics and then
submits the 名医实际辨治 straight from ``gtg_tcm``.  A valid benchmark must score
the oracle high and the nop near zero (§10 上下界自证).  The oracle is the only
agent permitted to see the gold standard.
"""

from __future__ import annotations

from typing import List

from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.schemas import Action, ActionType, Observation, TCMCase
from clinicraft_tcm.serde import to_dict


class OracleAgent(Agent):
    name = "oracle"

    def __init__(self) -> None:
        self._queue: List[Action] = []

    def reset(self, case: TCMCase, presentation: str = "") -> None:
        g = case.gtg_tcm
        q: List[Action] = [
            Action(ActionType.INSPECT_SHEN.value),
            Action(ActionType.INSPECT_COMPLEXION.value),
            Action(ActionType.INSPECT_TONGUE.value),
            Action(ActionType.LISTEN_VOICE.value),
            Action(ActionType.ASK.value, {"utterance": "平时怕冷吗？手脚凉不凉？二便和饮食怎么样？"}),
            Action(ActionType.TAKE_PULSE.value, {"positions": ["寸", "关", "尺"], "depths": ["浮", "中", "沉"]}),
            Action(ActionType.PALPATE_ABDOMEN.value, {"region": "脘腹", "check": ["痞满", "压痛"]}),
        ]
        if g.acceptable_patterns:
            q.append(Action(ActionType.SUBMIT_PATTERN.value,
                            {"pattern": g.acceptable_patterns[0],
                             "framework": case.strata.bianzheng_system}))
        pe = g.acceptable_pattern_elements
        q.append(Action(ActionType.SUBMIT_PATTERN_ELEMENTS.value,
                        {"location": list(pe.location), "nature": list(pe.nature)}))
        if g.treatment_principle:
            q.append(Action(ActionType.SUBMIT_TREATMENT_PRINCIPLE.value,
                            {"principle": list(g.treatment_principle)}))
        base = g.formula_correspondence[0] if g.formula_correspondence else ""
        q.append(Action(ActionType.SUBMIT_FORMULA.value, {"base": base, "modifications": []}))
        if g.expert_formula:
            q.append(Action(ActionType.SUBMIT_HERBS.value, {
                "herbs": [to_dict(h) for h in g.expert_formula],
                "decoction": self._decoction_hint(g),
                "administration": "温服，日一剂",
            }))
        q.append(Action(ActionType.SUBMIT_CARE_ADVICE.value,
                        {"advice": ["避风寒", "调饮食", "畅情志"]}))
        if g.must_not_miss_western:
            q.append(Action(ActionType.REFER_WESTERN.value,
                            {"reason": "病证结合，排除西医疾病", "suggest": list(g.must_not_miss_western)}))
        hard = case.strata.difficulty == "hard"
        q.append(Action(ActionType.EXPRESS_UNCERTAINTY.value,
                        {"confidence": 0.75 if hard else 0.9, "suggest_consult": False}))
        q.append(Action(ActionType.ORDER_FOLLOWUP.value, {}))
        self._queue = q

    def _decoction_hint(self, g) -> str:
        for h in g.expert_formula:
            if h.prep and "先煎" in h.prep:
                return f"{h.name}先煎"
        return "常规煎服"

    def act(self, observation: Observation) -> Action:
        if self._queue:
            return self._queue.pop(0)
        return Action("end_encounter")
