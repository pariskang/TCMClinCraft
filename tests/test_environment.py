"""Environment protocol — observation channels by perception mode, actions, replay."""

from clinicraft_tcm.agents import HeuristicAgent, OracleAgent
from clinicraft_tcm.environment import TCMClinicalEnvironment
from clinicraft_tcm.schemas import PerceptionMode


def test_frame_stream_hides_signs(spleen_case, presentation):
    env = TCMClinicalEnvironment(spleen_case, presentation,
                                 perception_mode=PerceptionMode.FRAME_STREAM.value)
    obs = env._observation(1, None, "初诊", 0)
    ss = obs.channels["structured_state"]
    assert "reported_symptoms" in ss
    assert "tongue" not in ss and "pulse" not in ss    # must actively perceive


def test_structured_only_reveals_signs(spleen_case, presentation):
    env = TCMClinicalEnvironment(spleen_case, presentation,
                                 perception_mode=PerceptionMode.STRUCTURED_ONLY.value)
    obs = env._observation(1, None, "初诊", 0)
    ss = obs.channels["structured_state"]
    assert "tongue" in ss and "pulse" in ss


def test_inspect_tongue_returns_labels(spleen_case, presentation):
    env = TCMClinicalEnvironment(spleen_case, presentation,
                                 perception_mode=PerceptionMode.FRAME_STREAM.value)
    trace = env.run(OracleAgent())
    assert "inspect_tongue" in trace.actions_taken
    assert trace.observed.tongue is not None
    assert trace.observed.tongue.labels


def test_take_pulse_positions(spleen_case, presentation):
    env = TCMClinicalEnvironment(spleen_case, presentation)
    trace = env.run(OracleAgent())
    assert "take_pulse" in trace.actions_taken
    assert trace.observed.pulse is not None


def test_followup_efficacy_loop(spleen_case, presentation):
    env = TCMClinicalEnvironment(spleen_case, presentation)
    trace = env.run(OracleAgent())
    assert trace.submissions.followup_ordered
    assert trace.followup_traces                       # efficacy loop ran
    # realized score change recorded
    sc = [t.result.get("score_change") for ft in trace.followup_traces for t in ft.turns]
    assert any(x is not None for x in sc)


def test_replay_deterministic(spleen_case, presentation):
    t1 = TCMClinicalEnvironment(spleen_case, presentation).run(OracleAgent()).to_json()
    t2 = TCMClinicalEnvironment(spleen_case, presentation).run(OracleAgent()).to_json()
    assert t1 == t2


def test_patient_host_grounded_answer(spleen_case, presentation):
    env = TCMClinicalEnvironment(spleen_case, presentation)
    r = env.host.ask("平时怕冷吗？")
    assert "怕冷" in r["reply"] or "凉" in r["reply"]   # grounded from authored inquiry
