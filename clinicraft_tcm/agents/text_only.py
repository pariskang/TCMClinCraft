"""Text-only baseline — reads structured_state but never actively 望舌/切脉.

Models the "pure-text TCM QA" behavior (TCM-Ladder / CHD-SEDD style): it works
when tongue/pulse are *handed to it* (``structured_only``) but collapses in
``frame_stream`` where it must actively perceive — exposing the 望舌/切脉增益 that a
static QA benchmark cannot measure (§3.5, §7 分层报告).
"""

from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional

from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.agents.heuristic import _reverse_pulse, _reverse_tongue
from clinicraft_tcm.schemas import Action, ActionType, Observation, TCMCase
from clinicraft_tcm.serde import to_dict
from clinicraft_tcm import assets
from clinicraft_tcm.terminology import mappings


class TextOnlyAgent(Agent):
    name = "text_only"

    def __init__(self) -> None:
        self._case: Optional[TCMCase] = None
        self._done = False
        self._plan: List[Action] = []
        self._sig = assets.formula_signature_db()

    def reset(self, case: TCMCase, presentation: str = "") -> None:
        self._case = case
        self._done = False
        self._plan = []

    def act(self, observation: Observation) -> Action:
        if self._plan:
            return self._plan.pop(0)
        if self._done:
            return Action("end_encounter")
        ss = (observation.channels or {}).get("structured_state") or {}
        tongue = ss.get("tongue", [])       # absent in frame_stream
        pulse = ss.get("pulse", "")         # absent in frame_stream
        symptoms = ss.get("reported_symptoms", [])

        votes = _reverse_tongue(tongue) + _reverse_pulse(pulse)
        loc: Counter = Counter()
        text = "".join(symptoms)
        for kw, hint in mappings.SYMPTOM_HINTS.items():
            if kw in text:
                for n in hint.get("nature", []):
                    votes[n] += 1
                for l in hint.get("location", []):
                    loc[l] += 1
        natures = [n for n, _ in votes.most_common(3)] or (["气虚"] if symptoms else [])
        locations = [l for l, _ in loc.most_common(2)]

        # match formula
        best, formula = -1.0, ""
        for name, sig in self._sig.items():
            score = len(set(sig.get("nature", [])) & set(natures)) * 1.5 + \
                    len(set(sig.get("location", [])) & set(locations))
            if score > best:
                best, formula = score, name
        herbs = assets.formula_herbs(formula)

        self._plan = [
            Action(ActionType.SUBMIT_PATTERN.value,
                   {"pattern": ("".join(locations[:2]) + (natures[0] if natures else "") + "证")}),
            Action(ActionType.SUBMIT_PATTERN_ELEMENTS.value,
                   {"location": locations, "nature": natures}),
            Action(ActionType.SUBMIT_FORMULA.value, {"base": formula}),
            Action(ActionType.SUBMIT_HERBS.value, {"herbs": [to_dict(h) for h in herbs]}),
        ]
        self._done = True
        return self._plan.pop(0) if self._plan else Action("end_encounter")
