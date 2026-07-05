"""Zheng-Xiang Grounding Engine (§4) — the TCM analogue of a physiology engine.

The ground truth of a TCM case is its **证候 (pattern)**; the four-diagnostics
*象 (signs)* are its outward expression.  Given a case's expert-consensus pattern
and pattern elements, this engine produces an internally self-consistent set of
signs (舌 / 脉 / 面色 / 神 / 症状) so that "舌脉症与证相符" — the TCM equivalent of
physiological self-consistency.

Authored `world_config` signs always win; the engine only *fills gaps* and
*validates* consistency, tagging each sign with its provenance
(``real_case | dataset_selected | rule_generated``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from clinicraft_tcm.schemas import (
    PatternElements,
    PulseSign,
    TongueSign,
    ZhengXiang,
)
from clinicraft_tcm.terminology import mappings, vocab
from clinicraft_tcm.zheng_xiang import pulse_rules, tongue_select


@dataclass
class ConsistencyReport:
    consistent: bool
    issues: List[str] = field(default_factory=list)
    checked: Dict[str, bool] = field(default_factory=dict)


class ZhengXiangEngine:
    """Generates / completes / validates the 证象 world state for a case."""

    def __init__(self, tongue_library=None, seed: int = 0) -> None:
        self.tongue_library = tongue_library
        self.seed = seed

    # ------------------------------------------------------------------ #
    # Generation: 证 → 象
    # ------------------------------------------------------------------ #
    def ground(self, zx: ZhengXiang) -> ZhengXiang:
        """Return a completed, self-consistent ZhengXiang (does not mutate input
        signs that are already authored)."""
        elements = zx.pattern_elements
        natures = [vocab.normalize_nature(n) for n in (elements.nature or [])]
        locations = [vocab.normalize_location(l) for l in (elements.location or [])]

        # Tongue — prefer authored; else select from library / rules.
        tongue = zx.tongue
        if not tongue.labels:
            tongue = tongue_select.select_tongue(
                natures, locations, library=self.tongue_library, seed=self.seed,
            )

        # Pulse — prefer authored overall; always fill positions from rules.
        pulse = pulse_rules.generate_pulse(natures, locations, base=zx.pulse, seed=self.seed)

        complexion = zx.complexion or self._complexion(natures, locations)
        shen = zx.shen or self._shen(natures)

        return ZhengXiang(
            consensus_pattern=zx.consensus_pattern,
            pattern_elements=elements,
            tongue=tongue,
            pulse=pulse,
            complexion=complexion,
            shen=shen,
            posture=zx.posture,
            voice=zx.voice or self._voice(natures),
            breath=zx.breath,
            odor=zx.odor,
            abdomen=zx.abdomen,
            skin=zx.skin,
            symptoms=list(zx.symptoms),
            collateral=zx.collateral,
            inquiry=dict(zx.inquiry or {}),
        )

    def _complexion(self, natures: List[str], locations: List[str]) -> str:
        for nat in natures:
            if nat in mappings.NATURE_TO_COMPLEXION:
                return mappings.NATURE_TO_COMPLEXION[nat]
        for loc in locations:
            if loc in mappings.LOCATION_TO_COMPLEXION:
                return mappings.LOCATION_TO_COMPLEXION[loc]
        return "面色如常"

    def _shen(self, natures: List[str]) -> str:
        for nat in natures:
            if nat in mappings.NATURE_TO_SHEN:
                return mappings.NATURE_TO_SHEN[nat]
        return "得神"

    def _voice(self, natures: List[str]) -> str:
        if any(n in ("气虚", "阳虚", "血虚") for n in natures):
            return "语声低弱"
        if any(n in ("热", "火", "实") for n in natures):
            return "语声高亢"
        return "语声如常"

    # ------------------------------------------------------------------ #
    # Validation: 象 ⇄ 证 consistency (used by QC and the verifier)
    # ------------------------------------------------------------------ #
    def check_consistency(self, zx: ZhengXiang) -> ConsistencyReport:
        issues: List[str] = []
        checked: Dict[str, bool] = {}
        natures = [vocab.normalize_nature(n) for n in (zx.pattern_elements.nature or [])]

        # Pulse consistency
        pulse_ok = pulse_rules.pulse_matches_natures(zx.pulse, natures)
        checked["pulse"] = pulse_ok
        if not pulse_ok:
            issues.append(f"脉象『{zx.pulse.overall}』与病性 {natures} 不符")

        # Tongue consistency
        tongue_ok = tongue_select.tongue_matches_natures(zx.tongue.labels, natures)
        checked["tongue"] = tongue_ok
        if not tongue_ok:
            issues.append(f"舌象 {zx.tongue.labels} 与病性 {natures} 不符")

        return ConsistencyReport(consistent=not issues, issues=issues, checked=checked)
