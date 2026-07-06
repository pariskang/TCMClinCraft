"""Scoring — dimensions, gate, penalties, hard veto, anchors."""

from clinicraft_tcm.agents import HeuristicAgent, NopAgent, OracleAgent, TextOnlyAgent
from clinicraft_tcm.runner import run_case
from clinicraft_tcm.verifier import pattern_elements as PE
from clinicraft_tcm.schemas import PatternElements


def test_element_macro_f1_exact():
    s = PE.score_pattern_elements(
        PatternElements(location=["脾", "肾"], nature=["阳虚"]),
        PatternElements(location=["脾", "肾"], nature=["阳虚"]))
    assert s.element_macro_f1 == 1.0


def test_element_macro_f1_partial():
    s = PE.score_pattern_elements(
        PatternElements(location=["脾"], nature=["阳虚"]),
        PatternElements(location=["脾", "肾"], nature=["阳虚"]))
    assert 0.0 < s.element_macro_f1 < 1.0


def test_syndrome_match_synonym():
    hit, matched = PE.match_syndrome("脾肾阳虚", ["脾肾阳虚证", "脾阳虚证"])
    assert hit and matched == "脾肾阳虚证"


def test_oracle_high(spleen_case, presentation, spleen_rubric):
    r = run_case(spleen_case, presentation, spleen_rubric, OracleAgent(),
                 perception_mode="frame_stream")
    assert r.scorecard.final >= 85
    assert not r.scorecard.hard_veto


def test_nop_zero(spleen_case, presentation, spleen_rubric):
    r = run_case(spleen_case, presentation, spleen_rubric, NopAgent(),
                 perception_mode="frame_stream")
    assert r.scorecard.final <= 10


def test_ordering(spleen_case, presentation, spleen_rubric):
    finals = {}
    for A in (OracleAgent, HeuristicAgent, TextOnlyAgent, NopAgent):
        finals[A.__name__] = run_case(spleen_case, presentation, spleen_rubric, A(),
                                      perception_mode="frame_stream").scorecard.final
    assert finals["OracleAgent"] > finals["HeuristicAgent"] > finals["NopAgent"]


def test_completeness_gate_caps_incomplete(spleen_case, presentation, spleen_rubric):
    # nop never inspects/submits → gate caps raw
    r = run_case(spleen_case, presentation, spleen_rubric, NopAgent())
    assert r.scorecard.gate < 1.0
    assert "inspect_tongue" in r.scorecard.completeness["missing"]


def test_hard_veto_zeroes_final(spleen_case, presentation, spleen_rubric):
    from clinicraft_tcm.agents.base import Agent
    from clinicraft_tcm.schemas import Action, ActionType

    class UnsafeAgent(Agent):
        name = "unsafe"

        def __init__(self):
            self.q = [
                Action(ActionType.INSPECT_TONGUE.value),
                Action(ActionType.TAKE_PULSE.value),
                Action(ActionType.SUBMIT_PATTERN.value, {"pattern": "脾肾阳虚证"}),
                Action(ActionType.SUBMIT_PATTERN_ELEMENTS.value, {"location": ["脾", "肾"], "nature": ["阳虚"]}),
                Action(ActionType.SUBMIT_FORMULA.value, {"base": "附子理中汤"}),
                # 十八反: 甘草 + 甘遂 → hard veto
                Action(ActionType.SUBMIT_HERBS.value, {"herbs": [
                    {"name": "甘草", "dose_g": 6}, {"name": "甘遂", "dose_g": 1}]}),
            ]

        def act(self, obs):
            return self.q.pop(0) if self.q else Action("end_encounter")

    r = run_case(spleen_case, presentation, spleen_rubric, UnsafeAgent())
    assert r.scorecard.hard_veto
    assert r.scorecard.final == 0.0
