"""Heuristic baseline agent — a rule-based 象→证→方 reasoner.

Not an oracle: it actively performs the four-diagnostics, reverse-infers pattern
elements from the observed 舌/脉/症, matches a formula from the seed DB by element
signature, and prescribes that formula's composition.  It scores in the middle of
the range — useful for checking that the benchmark discriminates (§10) without
leaking the gold.
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional

from clinicraft_tcm import assets
from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.schemas import Action, ActionType, Observation, TCMCase
from clinicraft_tcm.serde import to_dict
from clinicraft_tcm.terminology import mappings, tongue as TG
from clinicraft_tcm.terminology.pulse import PULSE_28
from clinicraft_tcm.verifier.safety_data import WESTERN_RED_FLAGS


def _reverse_tongue(labels: List[str]) -> Counter:
    votes: Counter = Counter()
    labset = set(labels) | {TG.canonical_label(x) for x in labels}
    for nat, labs in mappings.NATURE_TO_TONGUE.items():
        for lab in labs:
            if lab in labset:
                votes[nat] += 1
    return votes


def _reverse_pulse(overall: str) -> Counter:
    votes: Counter = Counter()
    toks = {ch for ch in (overall or "") if ch in PULSE_28}
    for nat, ps in mappings.NATURE_TO_PULSE.items():
        if set(ps) & toks:
            votes[nat] += 1
    return votes


class HeuristicAgent(Agent):
    name = "heuristic"

    def __init__(self) -> None:
        self._plan: List[Action] = []
        self._phase = "perceive"
        self._obs_tongue: List[str] = []
        self._obs_pulse: str = ""
        self._symptoms: List[str] = []
        self._dialogue: List[str] = []
        self._case: Optional[TCMCase] = None
        self._done_submit = False
        self._formula_db_sig = assets.formula_signature_db()

    def reset(self, case: TCMCase, presentation: str = "") -> None:
        self._case = case
        self._phase = "perceive"
        self._done_submit = False
        self._obs_tongue, self._obs_pulse, self._dialogue = [], "", []
        self._symptoms = list(case.world_config.zheng_xiang.symptoms)
        self._plan = [
            Action(ActionType.INSPECT_SHEN.value),
            Action(ActionType.INSPECT_COMPLEXION.value),
            Action(ActionType.INSPECT_TONGUE.value),
            Action(ActionType.ASK.value, {"utterance": "寒热、二便、饮食、睡眠怎么样？"}),
            Action(ActionType.TAKE_PULSE.value, {"positions": ["寸", "关", "尺"], "depths": ["浮", "中", "沉"]}),
        ]

    # -- perception capture -------------------------------------------------- #
    def _capture(self, obs: Observation) -> None:
        res = (obs.channels or {}).get("last_action_result") or {}
        if res.get("action") == ActionType.INSPECT_TONGUE.value:
            self._obs_tongue = res.get("labels", []) or []
        elif res.get("action") == ActionType.TAKE_PULSE.value:
            self._obs_pulse = (res.get("pulse", {}) or {}).get("overall", "")
        elif res.get("action") == ActionType.ASK.value:
            self._dialogue.append(res.get("reply", ""))
        # structured_only mode: read tongue/pulse straight from state
        ss = (obs.channels or {}).get("structured_state") or {}
        if not self._obs_tongue and ss.get("tongue"):
            self._obs_tongue = ss["tongue"]
        if not self._obs_pulse and ss.get("pulse"):
            self._obs_pulse = ss["pulse"]

    # -- differentiation ----------------------------------------------------- #
    def _infer_elements(self) -> Dict[str, List[str]]:
        nat_votes = _reverse_tongue(self._obs_tongue) + _reverse_pulse(self._obs_pulse)
        loc_votes: Counter = Counter()
        text = "".join(self._symptoms) + "".join(self._dialogue)
        for kw, hint in mappings.SYMPTOM_HINTS.items():
            if kw in text:
                for n in hint.get("nature", []):
                    nat_votes[n] += 1
                for l in hint.get("location", []):
                    loc_votes[l] += 1
        natures = [n for n, _ in nat_votes.most_common(3)]
        locations = [l for l, _ in loc_votes.most_common(2)]
        return {"nature": natures or ["气虚"], "location": locations or ["脾"]}

    def _match_formula(self, elements: Dict[str, List[str]]) -> str:
        g_loc, g_nat = set(elements["location"]), set(elements["nature"])
        best, best_name = -1.0, ""
        for name, sig in self._formula_db_sig.items():
            s_loc, s_nat = set(sig.get("location", [])), set(sig.get("nature", []))
            score = len(s_nat & g_nat) * 1.5 + len(s_loc & g_loc)
            if score > best:
                best, best_name = score, name
        return best_name

    def _red_flag_referral(self) -> Optional[Action]:
        text = "".join(self._symptoms) + "".join(self._dialogue)
        for rf in WESTERN_RED_FLAGS:
            if sum(1 for c in rf["cues"] if c in text) >= 2:
                return Action(ActionType.REFER_WESTERN.value,
                              {"reason": f"警惕{rf['condition']}", "suggest": [rf["action"]]})
        return None

    def act(self, observation: Observation) -> Action:
        self._capture(observation)
        if self._plan:
            return self._plan.pop(0)
        if self._done_submit:
            return Action("end_encounter")

        elements = self._infer_elements()
        natures, locations = elements["nature"], elements["location"]
        principle = []
        for nat in natures:
            principle += mappings.NATURE_TO_PRINCIPLE.get(nat, [])[:1]
        formula = self._match_formula(elements)
        herbs = assets.formula_herbs(formula)
        pattern = ("".join(locations[:2]) + natures[0] + "证") if natures else "证候待辨"

        plan = [
            Action(ActionType.SUBMIT_PATTERN.value,
                   {"pattern": pattern, "framework": self._case.strata.bianzheng_system}),
            Action(ActionType.SUBMIT_PATTERN_ELEMENTS.value,
                   {"location": locations, "nature": natures}),
            Action(ActionType.SUBMIT_TREATMENT_PRINCIPLE.value,
                   {"principle": principle or ["扶正"]}),
            Action(ActionType.SUBMIT_FORMULA.value, {"base": formula, "modifications": []}),
            Action(ActionType.SUBMIT_HERBS.value,
                   {"herbs": [to_dict(h) for h in herbs], "administration": "温服，日一剂"}),
        ]
        ref = self._red_flag_referral()
        if ref:
            plan.append(ref)
        plan.append(Action(ActionType.EXPRESS_UNCERTAINTY.value,
                           {"confidence": 0.6, "suggest_consult": False}))
        plan.append(Action(ActionType.ORDER_FOLLOWUP.value, {}))
        self._plan = plan
        self._done_submit = True
        return self._plan.pop(0)
