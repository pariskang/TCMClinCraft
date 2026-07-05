"""Zheng-Xiang grounding — 证→象 consistency, pulse/tongue generation, efficacy."""

from clinicraft_tcm.schemas import Followup, PatternElements, PulseSign, ZhengXiang
from clinicraft_tcm.zheng_xiang import ZhengXiangEngine
from clinicraft_tcm.zheng_xiang import efficacy as EFF
from clinicraft_tcm.zheng_xiang import pulse_rules, tongue_select


def test_ground_fills_signs():
    zx = ZhengXiang(consensus_pattern="脾肾阳虚证",
                    pattern_elements=PatternElements(location=["脾", "肾"], nature=["阳虚"]))
    g = ZhengXiangEngine(seed=1).ground(zx)
    assert g.tongue.labels                      # tongue filled
    assert g.pulse.overall                       # pulse filled
    assert g.complexion and g.shen               # complexion/shen filled
    # 寸关尺 populated
    assert set(g.pulse.positions.keys()) == {"寸", "关", "尺"}


def test_ground_preserves_authored():
    zx = ZhengXiang(pattern_elements=PatternElements(nature=["阳虚"]),
                    complexion="㿠白少华", inquiry={"寒热": "怕冷"})
    g = ZhengXiangEngine().ground(zx)
    assert g.complexion == "㿠白少华"
    assert g.inquiry.get("寒热") == "怕冷"          # inquiry preserved (regression)


def test_pulse_matches_natures():
    p = pulse_rules.generate_pulse(["阳虚"], ["脾", "肾"])
    assert pulse_rules.pulse_matches_natures(p, ["阳虚"])


def test_tongue_matches_natures():
    labels = tongue_select.natures_to_tongue_labels(["阳虚"], ["脾"])
    assert tongue_select.tongue_matches_natures(labels, ["阳虚"])


def test_consistency_detects_mismatch():
    # 热证 pattern but a 淡白 (cold) tongue → inconsistent
    zx = ZhengXiang(pattern_elements=PatternElements(nature=["热"]))
    g = ZhengXiangEngine().ground(zx)
    g.tongue.labels = ["淡白", "白苔"]
    g.pulse = PulseSign(overall="迟")
    report = ZhengXiangEngine().check_consistency(g)
    assert not report.consistent


def test_efficacy_high_fidelity_improves():
    fu = Followup(visit="复诊", delta={"泄泻": "减"}, score_change=-8)
    out = EFF.evolve(fu, treatment_fidelity=0.95)
    assert out.realized_score_change < 0             # improvement
    assert out.evolved_symptoms_delta["泄泻"] == "减"


def test_efficacy_low_fidelity_no_improve():
    fu = Followup(visit="复诊", delta={"泄泻": "减"}, score_change=-8)
    out = EFF.evolve(fu, treatment_fidelity=0.1)
    assert out.evolved_symptoms_delta["泄泻"] == "平"   # no improvement
