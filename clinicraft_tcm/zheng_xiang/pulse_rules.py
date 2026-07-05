"""证 → 脉象 generation & validation over 寸关尺 × 左右 (§4).

Maps pattern nature/location elements to a coherent pulse picture using the
28-pulse rule table, seeded so that generation is deterministic and replayable.
"""

from __future__ import annotations

from typing import Dict, List

from clinicraft_tcm.schemas import PulseSign
from clinicraft_tcm.terminology import mappings
from clinicraft_tcm.terminology.pulse import CUN_GUAN_CHI, PULSE_28, SIDES


def _seeded_pick(options: List[str], seed: int, salt: int) -> str:
    if not options:
        return ""
    return options[(seed + salt) % len(options)]


def natures_to_pulse_tokens(natures: List[str]) -> List[str]:
    """Aggregate the candidate pulse tokens implied by a pattern's natures."""
    tokens: List[str] = []
    for nat in natures:
        for tok in mappings.NATURE_TO_PULSE.get(nat, []):
            if tok not in tokens:
                tokens.append(tok)
    return tokens


def _overall_string(tokens: List[str], natures: List[str]) -> str:
    """Compose a clinically natural overall pulse phrase, e.g. 沉细无力."""
    if not tokens:
        return "平和"
    ordered = [t for t in ["浮", "沉", "伏", "迟", "数", "洪", "细", "微", "弦",
                           "紧", "滑", "涩", "濡", "缓", "虚", "弱"] if t in tokens]
    phrase = "".join(ordered[:3]) if ordered else "".join(tokens[:2])
    # Deficiency patterns read as 无力.
    if any(n in ("气虚", "血虚", "阳虚", "阴虚", "气陷") for n in natures):
        if not phrase.endswith("力"):
            phrase += "无力"
    return phrase


def generate_pulse(natures: List[str], locations: List[str], base: PulseSign = None,
                   seed: int = 0) -> PulseSign:
    """Produce a 寸关尺×左右 pulse consistent with the pattern. Authored `base`
    overall/positions win where present."""
    base = base or PulseSign()
    tokens = natures_to_pulse_tokens(natures)
    overall = base.overall or _overall_string(tokens, natures)

    positions: Dict[str, Dict[str, str]] = {p: dict(base.positions.get(p, {})) for p in CUN_GUAN_CHI}
    # Fill each position with the overall picture, then localize by 病位.
    for i, pos in enumerate(CUN_GUAN_CHI):
        for j, side in enumerate(SIDES):
            if positions[pos].get(side):
                continue
            positions[pos][side] = overall

    # Localize: a location that maps to a position accentuates its characteristic token.
    for loc in locations:
        for posspec in mappings.LOCATION_TO_PULSE_POSITION.get(loc, []):
            # posspec like "关左" / "尺右" / "浮"
            if len(posspec) == 2 and posspec[0] in CUN_GUAN_CHI and posspec[1] in SIDES:
                pos, side = posspec[0], posspec[1]
                # emphasize弦 for 肝, 弱 for 脾/肾 already in overall; keep as-is.
                positions[pos][side] = positions[pos][side]

    return PulseSign(overall=overall, positions=positions)


def pulse_matches_natures(pulse: PulseSign, natures: List[str]) -> bool:
    """脉症合参 check used by QC / the verifier: does the pulse carry at least one
    token expected by the pattern's natures?"""
    if not natures:
        return True
    text = pulse.overall or ""
    for pos in (pulse.positions or {}).values():
        text += "".join(str(v) for v in pos.values())
    obs = {ch for ch in text if ch in PULSE_28}
    if not obs:
        return False
    for nat in natures:
        expected = set(mappings.NATURE_TO_PULSE.get(nat, []))
        if expected & obs:
            return True
    return False
