"""Stage 2 helper — terminology standardization & pattern-element normalization (§6).

Normalizes free-text pattern elements onto the controlled vocabularies, validates
coverage, and flags out-of-vocabulary terms for human review (κ≥0.8 sampling).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from clinicraft_tcm.schemas import PatternElements
from clinicraft_tcm.terminology import vocab


@dataclass
class AnnotationQC:
    normalized: PatternElements
    oov_location: List[str] = field(default_factory=list)
    oov_nature: List[str] = field(default_factory=list)
    coverage: float = 1.0


def normalize_elements(elements: PatternElements) -> AnnotationQC:
    loc, oov_loc = [], []
    for x in elements.location or []:
        nx = vocab.normalize_location(x)
        (loc if vocab.is_valid_location(nx) else oov_loc).append(nx)
    nat, oov_nat = [], []
    for x in elements.nature or []:
        nx = vocab.normalize_nature(x)
        (nat if vocab.is_valid_nature(nx) else oov_nat).append(nx)

    total = len(loc) + len(oov_loc) + len(nat) + len(oov_nat)
    covered = len(loc) + len(nat)
    coverage = covered / total if total else 1.0
    return AnnotationQC(
        normalized=PatternElements(location=loc + oov_loc, nature=nat + oov_nat),
        oov_location=oov_loc, oov_nature=oov_nat, coverage=round(coverage, 3),
    )
