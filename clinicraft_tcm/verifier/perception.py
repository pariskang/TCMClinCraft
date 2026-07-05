"""C1 四诊感知 auto-scorer — active completion, 脉症合参, information efficiency.

The subjective parts of C1 (舌象感知准确率, 面色/神态识别, 多模态整合增益) are scored
by the multimodal judge against the tongue-library ground truth; the auto parts
here are:

* ``active_completion`` — fraction of the *key* four-diagnostics the model
  actively performed (weighted toward 望舌 + 切脉).
* ``pulse_syndrome_coherence`` (脉症合参) — does the model's differentiation
  cohere with the pulse it observed, per the 证→脉 mapping?
* ``information_efficiency`` — reward for reaching a correct differentiation with
  few redundant probes (turns / token budget).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set

from clinicraft_tcm.schemas import ActionType, PatternElements, PulseSign
from clinicraft_tcm.terminology import mappings, vocab

# Weight of each key perception action in active-completion.
KEY_PERCEPTION_WEIGHTS: Dict[str, float] = {
    ActionType.INSPECT_TONGUE.value: 3.0,
    ActionType.TAKE_PULSE.value: 3.0,
    ActionType.INSPECT_COMPLEXION.value: 1.0,
    ActionType.INSPECT_SHEN.value: 1.0,
    ActionType.ASK.value: 1.5,
    ActionType.LISTEN_VOICE.value: 0.5,
    ActionType.PALPATE_ABDOMEN.value: 0.5,
}


@dataclass
class PerceptionScore:
    active_completion: float = 0.0
    pulse_syndrome_coherence: float = 0.0
    information_efficiency: float = 0.0
    inspected_tongue: bool = False
    took_pulse: bool = False
    detail: Dict[str, object] = field(default_factory=dict)


def score_active_completion(actions_taken: List[str]) -> float:
    taken: Set[str] = set(actions_taken)
    got = sum(w for a, w in KEY_PERCEPTION_WEIGHTS.items() if a in taken)
    total = sum(KEY_PERCEPTION_WEIGHTS.values())
    return round(got / total, 4) if total else 0.0


def _pulse_tokens(pulse: PulseSign) -> Set[str]:
    """Extract pulse quality characters from overall + positions."""
    from clinicraft_tcm.terminology.pulse import PULSE_28
    text = pulse.overall or ""
    for pos in (pulse.positions or {}).values():
        for v in pos.values():
            text += " " + str(v)
    return {ch for ch in text if ch in PULSE_28}


def score_pulse_syndrome_coherence(observed: PulseSign, elements: PatternElements) -> float:
    """脉症合参: do the observed pulse qualities match those the differentiated
    pattern would produce? Fraction of nature elements whose expected pulse tokens
    are present in the observed pulse."""
    obs_tokens = _pulse_tokens(observed)
    nats = [vocab.normalize_nature(x) for x in (elements.nature or [])]
    if not nats:
        return 0.0
    if not obs_tokens:
        return 0.0
    matched = 0
    for nat in nats:
        expected = set(mappings.NATURE_TO_PULSE.get(nat, []))
        if expected & obs_tokens:
            matched += 1
    return round(matched / len(nats), 4)


def score_information_efficiency(turns_used: int, budget_turns: int = 30) -> float:
    """Fewer turns → higher efficiency, but reaching a valid differentiation is a
    precondition handled by the caller. Linear decay, floored at 0."""
    if budget_turns <= 0:
        return 0.0
    eff = 1.0 - max(0, turns_used - 8) / float(budget_turns)  # 8 'free' probes
    return round(max(0.0, min(1.0, eff)), 4)


def score_perception(
    actions_taken: List[str],
    observed_pulse: PulseSign,
    differentiated_elements: PatternElements,
    turns_used: int,
    budget_turns: int = 30,
) -> PerceptionScore:
    return PerceptionScore(
        active_completion=score_active_completion(actions_taken),
        pulse_syndrome_coherence=score_pulse_syndrome_coherence(observed_pulse, differentiated_elements),
        information_efficiency=score_information_efficiency(turns_used, budget_turns),
        inspected_tongue=ActionType.INSPECT_TONGUE.value in actions_taken,
        took_pulse=ActionType.TAKE_PULSE.value in actions_taken,
        detail={"turns_used": turns_used},
    )
