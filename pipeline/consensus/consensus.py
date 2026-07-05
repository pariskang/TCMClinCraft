"""Stage 2 — expert-consensus gold standard (§6 阶段2).

≥3 主任医师 (名老中医优先) give, per case, an *acceptable set* of syndromes /
pattern-elements / treatment-principles / formulas, plus efficacy judgement.
Delphi convergence is recorded with an agreement statistic (κ / Kendall's W).
This module aggregates raw expert annotations into a :class:`GoldStandard` plus a
consensus report.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, List, Optional

from clinicraft_tcm.schemas import GoldStandard, HerbSpec, PatternElements
from clinicraft_tcm.serde import from_dict


@dataclass
class ExpertAnnotation:
    expert_id: str
    patterns: List[str] = field(default_factory=list)
    pattern_elements: PatternElements = field(default_factory=PatternElements)
    treatment_principle: List[str] = field(default_factory=list)
    formulas: List[str] = field(default_factory=list)
    efficacy_score_change: Optional[float] = None


@dataclass
class ConsensusReport:
    n_experts: int
    agreement_pattern: float          # fraction agreeing on the modal pattern
    fleiss_like_kappa: float          # simple multi-rater agreement proxy
    accepted_patterns: List[str] = field(default_factory=list)
    disagreements: Dict[str, List[str]] = field(default_factory=dict)


def _pairwise_agreement(sets: List[set]) -> float:
    """Mean Jaccard over expert pairs — a lightweight multi-rater agreement proxy."""
    if len(sets) < 2:
        return 1.0
    scores = []
    for a, b in combinations(sets, 2):
        if not a and not b:
            scores.append(1.0)
        elif not (a | b):
            scores.append(1.0)
        else:
            scores.append(len(a & b) / len(a | b))
    return sum(scores) / len(scores) if scores else 1.0


def aggregate(annotations: List[ExpertAnnotation], accept_threshold: float = 0.34):
    """Return (GoldStandard, ConsensusReport).

    A pattern/element/formula enters the *acceptable set* if endorsed by at least
    ``accept_threshold`` of experts (default: at least one of three)."""
    n = len(annotations)
    if n == 0:
        return GoldStandard(), ConsensusReport(0, 0.0, 0.0)

    def accepted(getter) -> List[str]:
        c: Counter = Counter()
        for a in annotations:
            for x in getter(a):
                c[x] += 1
        return [x for x, k in c.most_common() if k / n >= accept_threshold]

    acc_patterns = accepted(lambda a: a.patterns)
    acc_principle = accepted(lambda a: a.treatment_principle)
    acc_formula = accepted(lambda a: a.formulas)

    loc = accepted(lambda a: a.pattern_elements.location)
    nat = accepted(lambda a: a.pattern_elements.nature)

    pattern_sets = [set(a.patterns) for a in annotations]
    modal = Counter(p for a in annotations for p in a.patterns).most_common(1)
    agreement_pattern = (
        sum(1 for a in annotations if modal and modal[0][0] in a.patterns) / n if modal else 0.0
    )
    kappa = _pairwise_agreement(pattern_sets)

    effs = [a.efficacy_score_change for a in annotations if a.efficacy_score_change is not None]
    gold = GoldStandard(
        acceptable_patterns=acc_patterns,
        acceptable_pattern_elements=PatternElements(location=loc, nature=nat),
        treatment_principle=acc_principle,
        formula_correspondence=acc_formula,
        followup_score_targets={"复诊": round(sum(effs) / len(effs), 2)} if effs else {},
    )
    report = ConsensusReport(
        n_experts=n, agreement_pattern=round(agreement_pattern, 3),
        fleiss_like_kappa=round(kappa, 3), accepted_patterns=acc_patterns,
        disagreements={"patterns": sorted(set().union(*pattern_sets) - set(acc_patterns))},
    )
    return gold, report


def annotations_from_dicts(data: List[Dict]) -> List[ExpertAnnotation]:
    return [from_dict(ExpertAnnotation, d) for d in data]
