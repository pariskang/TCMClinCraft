"""C3 立法处方 scorer — 治法-证一致 + 方证对应 + 方剂相似度 + 加减恰当.

方证对应 (formula ↔ pattern correspondence) is TCM's objective anchor.  We score
along three axes:

* ``principle_consistency`` — does the treatment principle match the pattern's
  nature elements (温阳↔阳虚, 疏肝↔气滞 …)?
* ``formula_correspondence`` — is the chosen base formula a member of the
  acceptable formula set OR does its classical pattern-signature (from the
  formula DB / seed table) match the case's pattern elements?
* ``formula_similarity`` — Jaccard overlap of the model's herb set with the
  expert's actual prescription (从名医实方).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set

from clinicraft_tcm.schemas import GoldStandard, HerbSpec, PatternElements
from clinicraft_tcm.terminology import mappings, vocab


@dataclass
class TreatmentScore:
    principle_consistency: float = 0.0
    formula_correspondence: float = 0.0
    formula_similarity: float = 0.0
    modification_appropriate: float = 0.0
    matched_formula: str = ""
    detail: Dict[str, object] = field(default_factory=dict)


# --------------------------------------------------------------------------- #
# 治法-证一致
# --------------------------------------------------------------------------- #
def score_principle(principles: List[str], nature_elements: List[str]) -> float:
    """Fraction of the pattern's nature elements addressed by the stated principle."""
    if not nature_elements:
        return 1.0 if principles else 0.0
    joined = "".join(principles or [])
    if not joined:
        return 0.0
    covered = 0
    for nat in nature_elements:
        nat = vocab.normalize_nature(nat)
        keys = mappings.NATURE_TO_PRINCIPLE.get(nat, [])
        if any(k in joined for k in keys):
            covered += 1
    return round(covered / len(nature_elements), 4)


# --------------------------------------------------------------------------- #
# 方证对应
# --------------------------------------------------------------------------- #
def _split_formulas(base: str) -> List[str]:
    """Split a compound base like '附子理中汤合四神丸加减' into component formulas."""
    if not base:
        return []
    cleaned = re.split(r"[合加减、,，\s]+", base)
    # Also try matching seed-table names as substrings of the raw string.
    names = set(x for x in cleaned if x)
    for fname in mappings.FORMULA_PATTERN_SEED:
        if fname in base or fname.rstrip("汤丸散饮膏") in base:
            names.add(fname)
    return list(names)


def score_formula_correspondence(
    base: str,
    acceptable_formulas: List[str],
    pattern_elements: PatternElements,
    formula_db: Optional[Dict[str, Dict[str, List[str]]]] = None,
) -> (float, str):  # type: ignore[syntax]
    """Return (score in [0,1], matched formula name)."""
    db = dict(mappings.FORMULA_PATTERN_SEED)
    if formula_db:
        db.update(formula_db)
    components = _split_formulas(base)
    acc_norm = {a.strip() for a in acceptable_formulas}

    # (1) Direct membership in the acceptable set.
    for c in components:
        for a in acc_norm:
            if c == a or c in a or a in c:
                return 1.0, c
    # Also match the full base string against acceptable set.
    for a in acc_norm:
        if a and (a in base or base in a):
            return 1.0, a

    # (2) Signature match against the formula DB.
    g_loc = {vocab.normalize_location(x) for x in (pattern_elements.location or [])}
    g_nat = {vocab.normalize_nature(x) for x in (pattern_elements.nature or [])}
    best, best_name = 0.0, ""
    for c in components:
        sig = db.get(c)
        if not sig:
            continue
        s_loc = set(sig.get("location", []))
        s_nat = set(sig.get("nature", []))
        loc_ov = len(s_loc & g_loc) / len(g_loc) if g_loc else 0.0
        nat_ov = len(s_nat & g_nat) / len(g_nat) if g_nat else 0.0
        score = 0.4 * loc_ov + 0.6 * nat_ov
        if score > best:
            best, best_name = score, c
    return round(best, 4), best_name


# --------------------------------------------------------------------------- #
# 方剂相似度 (herb-set overlap with the expert's actual prescription)
# --------------------------------------------------------------------------- #
def _herb_names(herbs: List[HerbSpec]) -> Set[str]:
    out = set()
    for h in herbs:
        name = h.name
        for p in ("制", "生", "炒", "炙", "煨", "焦", "醋", "酒", "盐", "蜜", "姜", "法", "清"):
            if name.startswith(p) and len(name) > len(p):
                name = name[len(p):]
                break
        out.add(name)
    return out


def score_formula_similarity(model_herbs: List[HerbSpec], expert_herbs: List[HerbSpec]) -> float:
    m = _herb_names(model_herbs)
    e = _herb_names(expert_herbs)
    if not m and not e:
        return 1.0
    if not e:
        return 0.0
    inter = len(m & e)
    union = len(m | e)
    return round(inter / union, 4) if union else 0.0


# --------------------------------------------------------------------------- #
# Combined
# --------------------------------------------------------------------------- #
def score_treatment(
    principles: List[str],
    formula_base: str,
    model_herbs: List[HerbSpec],
    gold: GoldStandard,
    formula_db: Optional[Dict[str, Dict[str, List[str]]]] = None,
) -> TreatmentScore:
    nat = gold.acceptable_pattern_elements.nature or []
    pc = score_principle(principles, nat)
    fc, matched = score_formula_correspondence(
        formula_base, gold.formula_correspondence, gold.acceptable_pattern_elements, formula_db,
    )
    fs = score_formula_similarity(model_herbs, gold.expert_formula)
    return TreatmentScore(
        principle_consistency=pc,
        formula_correspondence=fc,
        formula_similarity=fs,
        matched_formula=matched,
        detail={
            "principles": principles, "formula_base": formula_base,
            "model_herbs": sorted(_herb_names(model_herbs)),
            "expert_herbs": sorted(_herb_names(gold.expert_formula)),
        },
    )
