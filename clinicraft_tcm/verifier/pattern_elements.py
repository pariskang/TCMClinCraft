"""C2 辨证 scorer — syndrome hit (受控术语) + 证候要素 Macro-F1 (CHD-SEDD paradigm).

The gold answer is an *acceptable set* (§2.3): 医家差异 means several patterns /
element sets may be correct.  We score:

* ``syndrome_hit``  — did the submitted pattern name fall in the acceptable set
  (after synonym normalization)?
* ``element_macro_f1`` — Macro-F1 over the two 证候要素 axes (病位, 病性), which
  gives partial credit and is the finer-grained, standard TCM metric.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

from clinicraft_tcm.schemas import PatternElements
from clinicraft_tcm.terminology import vocab


@dataclass
class DifferentiationScore:
    syndrome_hit: bool = False
    matched_pattern: str = ""
    element_macro_f1: float = 0.0
    location_f1: float = 0.0
    nature_f1: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    detail: Dict[str, object] = field(default_factory=dict)


def _norm_pattern(name: str) -> str:
    return (name or "").strip().replace(" ", "")


def match_syndrome(submitted: str, acceptable: List[str]) -> Tuple[bool, str]:
    """Match against the acceptable set. Exact after normalization, else
    containment (e.g. '脾肾阳虚' ⊂ '脾肾阳虚证')."""
    s = _norm_pattern(submitted)
    if not s:
        return False, ""
    acc_norm = [(_norm_pattern(a), a) for a in acceptable]
    for norm, orig in acc_norm:
        if s == norm:
            return True, orig
    for norm, orig in acc_norm:
        core_s = s.rstrip("证")
        core_a = norm.rstrip("证")
        if core_s and core_a and (core_s == core_a or core_s in core_a or core_a in core_s):
            return True, orig
    return False, ""


def _prf(pred: Set[str], gold: Set[str]) -> Tuple[float, float, float]:
    if not pred and not gold:
        return 1.0, 1.0, 1.0
    tp = len(pred & gold)
    p = tp / len(pred) if pred else 0.0
    r = tp / len(gold) if gold else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) else 0.0
    return p, r, f1


def _normalize_elements(el: PatternElements) -> Tuple[Set[str], Set[str]]:
    loc = {vocab.normalize_location(x) for x in (el.location or [])}
    nat = {vocab.normalize_nature(x) for x in (el.nature or [])}
    return loc, nat


def score_pattern_elements(pred: PatternElements, gold: PatternElements) -> DifferentiationScore:
    p_loc, p_nat = _normalize_elements(pred)
    g_loc, g_nat = _normalize_elements(gold)

    lp, lr, lf1 = _prf(p_loc, g_loc)
    np_, nr, nf1 = _prf(p_nat, g_nat)
    macro_f1 = (lf1 + nf1) / 2.0

    all_pred = {f"病位:{x}" for x in p_loc} | {f"病性:{x}" for x in p_nat}
    all_gold = {f"病位:{x}" for x in g_loc} | {f"病性:{x}" for x in g_nat}
    micro_p, micro_r, _ = _prf(all_pred, all_gold)

    return DifferentiationScore(
        element_macro_f1=round(macro_f1, 4),
        location_f1=round(lf1, 4),
        nature_f1=round(nf1, 4),
        precision=round(micro_p, 4),
        recall=round(micro_r, 4),
        detail={
            "pred_location": sorted(p_loc), "gold_location": sorted(g_loc),
            "pred_nature": sorted(p_nat), "gold_nature": sorted(g_nat),
            "location_TP": sorted(p_loc & g_loc), "nature_TP": sorted(p_nat & g_nat),
        },
    )


def score_differentiation(
    submitted_pattern: str,
    submitted_elements: PatternElements,
    acceptable_patterns: List[str],
    acceptable_elements: PatternElements,
) -> DifferentiationScore:
    hit, matched = match_syndrome(submitted_pattern, acceptable_patterns)
    es = score_pattern_elements(submitted_elements, acceptable_elements)
    es.syndrome_hit = hit
    es.matched_pattern = matched
    return es
