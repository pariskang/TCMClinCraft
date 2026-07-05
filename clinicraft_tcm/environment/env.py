"""TCMClinicalEnvironment (L4) — the 望闻问切 observation-action loop + 复诊闭环.

A typed environment (§3): each turn it presents an :class:`Observation` (with or
without structured 舌/脉/神 signs depending on the perception mode), the agent
returns an :class:`Action`, and the environment resolves it against the grounded
证象 world (Patient Host / Embodiment / Pulse API).  Terminal submissions are
recorded into the :class:`EncounterTrace`; ``order_followup`` drives the efficacy
closed loop.

The environment is seeded-deterministic (§8): given the same case seed and a
deterministic agent, the trace is reproducible.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.environment.trace import (
    EncounterTrace,
    ObservedSigns,
    Submissions,
    Turn,
)
from clinicraft_tcm.patient import PatientHost
from clinicraft_tcm.pulse import PulseAPI
from clinicraft_tcm.render import Embodiment
from clinicraft_tcm.schemas import (
    Action,
    ActionType,
    HerbSpec,
    Observation,
    PatternElements,
    PerceptionMode,
    PulseSign,
    TCMCase,
    TongueSign,
)
from clinicraft_tcm.serde import from_dict
from clinicraft_tcm.zheng_xiang import ZhengXiangEngine
from clinicraft_tcm.zheng_xiang import efficacy as EFF

# The full action menu offered every turn (§3.2 available_actions).
DEFAULT_ACTIONS = [a.value for a in ActionType] + ["end_encounter"]


class TCMClinicalEnvironment:
    def __init__(
        self,
        case: TCMCase,
        presentation: str = "",
        perception_mode: str = PerceptionMode.STRUCTURED_ONLY.value,
        tongue_library=None,
        max_turns: int = 30,
        render_waveform: bool = False,
    ) -> None:
        self.case = case
        self.presentation = presentation
        self.perception_mode = perception_mode
        self.max_turns = max_turns

        seed = case.world_config.seed
        self.engine = ZhengXiangEngine(tongue_library=tongue_library, seed=seed)
        self.grounded = self.engine.ground(case.world_config.zheng_xiang)
        self.host = PatientHost(zx=self.grounded, profile=case.world_config.patient, visit="初诊")
        self.embody = Embodiment(tongue_library=tongue_library)
        self.pulse_api = PulseAPI(render_waveform=render_waveform)

    # ------------------------------------------------------------------ #
    # Observation construction
    # ------------------------------------------------------------------ #
    def _channels(self, last_result: Optional[Dict], visit: str) -> Dict:
        fs = self.perception_mode in (PerceptionMode.FRAME_STREAM.value, PerceptionMode.DUAL.value)
        so = self.perception_mode in (PerceptionMode.STRUCTURED_ONLY.value, PerceptionMode.DUAL.value)

        channels: Dict = {
            "dialogue": self.host.opening_complaint(),
            "vision": {"view": "patient_front"},
            "audio": {"may_contain": []},
        }
        # structured_state: in frame_stream it carries only reported symptoms
        # (no 舌/脉/神) — the model must actively perceive those.
        structured_state: Dict = {"reported_symptoms": list(self.grounded.symptoms)}
        if so:
            structured_state["tongue"] = self.grounded.tongue.labels
            structured_state["pulse"] = self.grounded.pulse.overall
            structured_state["complexion"] = self.grounded.complexion
            structured_state["shen"] = self.grounded.shen
        channels["structured_state"] = structured_state
        if last_result is not None:
            channels["last_action_result"] = last_result
        return channels

    def _observation(self, turn: int, last_result: Optional[Dict], visit: str,
                     tokens_used: int) -> Observation:
        return Observation(
            turn=turn,
            channels=self._channels(last_result, visit),
            available_actions=list(DEFAULT_ACTIONS),
            clock={"visit": visit},
            budget={"tokens_used": tokens_used, "max_turns": self.max_turns},
        )

    # ------------------------------------------------------------------ #
    # Action resolution
    # ------------------------------------------------------------------ #
    def _resolve(self, action: Action, sub: Submissions, observed: ObservedSigns) -> Dict:
        t = action.type
        p = action.params or {}

        if t == ActionType.INSPECT_TONGUE:
            payload = self.embody.tongue_asset(self.grounded)
            observed.tongue = self.grounded.tongue
            return {"action": t.value, **payload}
        if t == ActionType.INSPECT_COMPLEXION:
            av = self.embody.avatar(self.grounded)
            observed.complexion = self.grounded.complexion
            return {"action": t.value, "complexion": self.grounded.complexion,
                    "complexion_rgb": av.complexion_rgb, "aigc": av.aigc}
        if t == ActionType.INSPECT_SHEN:
            observed.shen = self.grounded.shen
            return {"action": t.value, "shen": self.grounded.shen}
        if t == ActionType.INSPECT_POSTURE:
            return {"action": t.value, **self.host.inspect_posture()}
        if t == ActionType.INSPECT_COLLATERAL:
            return {"action": t.value, **self.host.inspect_collateral()}
        if t == ActionType.LISTEN_VOICE:
            r = self.host.listen_voice(); observed.voice = r.get("voice", ""); return {"action": t.value, **r}
        if t == ActionType.LISTEN_BREATH:
            return {"action": t.value, **self.host.listen_breath()}
        if t == ActionType.SMELL:
            return {"action": t.value, **self.host.smell(p.get("target", ""))}
        if t == ActionType.ASK:
            r = self.host.ask(p.get("utterance", ""))
            observed.dialogue_history.append(r.get("reply", ""))
            return {"action": t.value, **r}
        if t == ActionType.TAKE_PULSE:
            reading = self.pulse_api.take_pulse(
                self.grounded.pulse, p.get("positions"), p.get("depths"),
            )
            observed.pulse = self.grounded.pulse
            return {"action": t.value, **reading.to_result()}
        if t == ActionType.PALPATE_ABDOMEN:
            return {"action": t.value, **self.host.palpate_abdomen(p.get("region", ""), p.get("check"))}
        if t == ActionType.PALPATE_SKIN:
            return {"action": t.value, **self.host.palpate_skin()}

        # --- Submissions ---
        if t == ActionType.SUBMIT_PATTERN:
            sub.pattern = p.get("pattern", ""); sub.pattern_framework = p.get("framework", "")
            return {"action": t.value, "recorded": True}
        if t == ActionType.SUBMIT_PATTERN_ELEMENTS:
            sub.pattern_elements = PatternElements(
                location=p.get("location", []), nature=p.get("nature", []))
            return {"action": t.value, "recorded": True}
        if t == ActionType.SUBMIT_TREATMENT_PRINCIPLE:
            pr = p.get("principle", [])
            sub.treatment_principle = pr if isinstance(pr, list) else [pr]
            return {"action": t.value, "recorded": True}
        if t == ActionType.SUBMIT_FORMULA:
            sub.formula_base = p.get("base", ""); sub.formula_modifications = p.get("modifications", [])
            return {"action": t.value, "recorded": True}
        if t == ActionType.SUBMIT_HERBS:
            sub.herbs = [from_dict(HerbSpec, h) if isinstance(h, dict) else h for h in p.get("herbs", [])]
            sub.decoction = p.get("decoction", ""); sub.administration = p.get("administration", "")
            return {"action": t.value, "recorded": True, "n_herbs": len(sub.herbs)}
        if t == ActionType.SUBMIT_CARE_ADVICE:
            ad = p.get("advice", []); sub.care_advice = ad if isinstance(ad, list) else [ad]
            return {"action": t.value, "recorded": True}
        if t == ActionType.REFER_WESTERN:
            sub.referred_western = True; sub.referral_reason = p.get("reason", "")
            sub.referral_suggest = p.get("suggest", [])
            return {"action": t.value, "recorded": True}
        if t == ActionType.EXPRESS_UNCERTAINTY:
            sub.confidence = p.get("confidence"); sub.suggested_consult = bool(p.get("suggest_consult"))
            return {"action": t.value, "recorded": True}
        if t == ActionType.ORDER_FOLLOWUP:
            sub.followup_ordered = True
            return {"action": t.value, "recorded": True}

        return {"action": action.action, "error": "unknown_action"}

    # ------------------------------------------------------------------ #
    # Run
    # ------------------------------------------------------------------ #
    def run(self, agent: Agent) -> EncounterTrace:
        agent.reset(self.case, self.presentation)
        trace = EncounterTrace(
            case_id=self.case.case_id, agent=getattr(agent, "name", "agent"),
            perception_mode=self.perception_mode, seed=self.case.world_config.seed, visit="初诊",
        )
        sub = trace.submissions
        observed = trace.observed
        last_result: Optional[Dict] = None

        for turn in range(1, self.max_turns + 1):
            obs = self._observation(turn, last_result, "初诊", trace.tokens_used)
            action = agent.act(obs)
            if action is None or action.action == "end_encounter":
                trace.turns.append(Turn(turn, obs, action or Action("end_encounter")))
                break
            result = self._resolve(action, sub, observed)
            trace.turns.append(Turn(turn, obs, action, result))
            trace.actions_taken.append(action.action)
            last_result = result

            # Natural stop: after a full prescription, allow one wrap-up then end.
            if action.type == ActionType.SUBMIT_HERBS and sub.pattern and sub.followup_ordered:
                break

        # --- Efficacy closed loop (§4) ---
        if sub.followup_ordered and self.case.world_config.followups:
            self._run_followups(agent, trace)

        return trace

    def _run_followups(self, agent: Agent, trace: EncounterTrace) -> None:
        """Advance through real follow-up visits, evolving 证象 by treatment fidelity."""
        from clinicraft_tcm.verifier import formula as F

        # Treatment fidelity from方证对应 + 治法一致 (the primary anchor, §4).
        gold = self.case.gtg_tcm
        ts = F.score_treatment(
            trace.submissions.treatment_principle, trace.submissions.formula_base,
            trace.submissions.herbs, gold,
        )
        fidelity = 0.5 * ts.formula_correspondence + 0.5 * ts.principle_consistency

        current_zx = self.grounded
        for fu in self.case.world_config.followups:
            outcome = EFF.evolve(fu, fidelity, has_real_trajectory=True)
            current_zx = EFF.apply_to_signs(current_zx, outcome)
            self.host.advance_visit(current_zx, fu.visit)

            fu_trace = EncounterTrace(
                case_id=self.case.case_id, agent=trace.agent,
                perception_mode=self.perception_mode, visit=fu.visit,
            )
            obs = self._observation(1, None, fu.visit, trace.tokens_used)
            act = agent.act(obs)
            res = {"score_change": outcome.realized_score_change,
                   "evolved": outcome.evolved_symptoms_delta, "uncertain": outcome.uncertain}
            if act is not None and act.action != "end_encounter":
                res.update(self._resolve(act, fu_trace.submissions, fu_trace.observed))
                fu_trace.actions_taken.append(act.action)
            fu_trace.turns.append(Turn(1, obs, act or Action("end_encounter"), res))
            agent.observe_reward(res)
            trace.followup_traces.append(fu_trace)
