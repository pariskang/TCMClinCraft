"""Serde round-trip, terminology vocab, pulse API, dashboard aggregation."""

from clinicraft_tcm.dashboard import build_report, to_markdown
from clinicraft_tcm.pulse import PulseAPI
from clinicraft_tcm.runner import run_case
from clinicraft_tcm.agents import HeuristicAgent, OracleAgent
from clinicraft_tcm.schemas import PulseSign, TCMCase
from clinicraft_tcm.serde import from_dict, to_dict
from clinicraft_tcm.terminology import pulse, tongue, vocab
from clinicraft_tcm.terminology.pulse import PULSE_28


def test_case_serde_roundtrip(spleen_case):
    d = to_dict(spleen_case)
    case2 = from_dict(TCMCase, d)
    assert case2.case_id == spleen_case.case_id
    assert case2.world_config.zheng_xiang.pattern_elements.nature == ["阳虚"]
    assert case2.gtg_tcm.expert_formula[0].name == "制附子"


def test_28_pulses():
    assert len(PULSE_28) == 28
    assert "沉" in PULSE_28 and "弦" in PULSE_28 and "代" in PULSE_28


def test_vocab_normalization():
    assert vocab.normalize_nature("水湿") == "水停"
    assert vocab.normalize_nature("瘀血") == "血瘀"
    assert vocab.is_valid_location("脾")
    assert vocab.is_valid_nature("阳虚")


def test_tongue_taxonomy():
    assert "淡白" in tongue.BODY_COLOR
    assert "齿痕" in tongue.SHAPE


def test_pulse_api_reading():
    api = PulseAPI(render_waveform=False)
    reading = api.take_pulse(PulseSign(overall="沉细无力"))
    assert set(reading.positions.keys()) == {"寸", "关", "尺"}
    assert reading.organ_map["寸"]["左"] == "心"


def test_pulse_api_waveform():
    api = PulseAPI(render_waveform=True)
    reading = api.take_pulse(PulseSign(overall="数"))
    assert reading.waveforms is not None
    assert len(next(iter(reading.waveforms.values()))) > 0


def test_dashboard_report(spleen_case, presentation, spleen_rubric):
    results = [run_case(spleen_case, presentation, spleen_rubric, A(), perception_mode=m)
               for A in (OracleAgent, HeuristicAgent) for m in ("structured_only", "frame_stream")]
    report = build_report(results, {spleen_case.case_id: spleen_case})
    assert report["n_encounters"] == 4
    assert "oracle" in report["agents"]
    md = to_markdown(report)
    assert "Leaderboard" in md
