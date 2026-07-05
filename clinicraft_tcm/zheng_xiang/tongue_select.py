"""证 → 舌象 selection & validation (§4).

When a real tongue image is available in the tongue library
(TonguExpert / TCM-Tongue), the engine *selects* an image whose labels match the
pattern (``source=dataset_selected``); otherwise it *generates* rule-based labels
(``source=rule_generated``).  Authored labels (``source=real_case``) always win.
"""

from __future__ import annotations

from typing import List, Optional

from clinicraft_tcm.schemas import TongueSign
from clinicraft_tcm.terminology import mappings, tongue


def natures_to_tongue_labels(natures: List[str], locations: List[str]) -> List[str]:
    labels: List[str] = []
    for nat in natures:
        for lab in mappings.NATURE_TO_TONGUE.get(nat, []):
            if lab not in labels:
                labels.append(lab)
    if not labels:
        labels = list(tongue.NORMAL_TONGUE)
    return labels


def select_tongue(natures: List[str], locations: List[str], library=None,
                  seed: int = 0) -> TongueSign:
    labels = natures_to_tongue_labels(natures, locations)
    if library is not None:
        match = library.find_by_labels(labels, seed=seed)
        if match is not None:
            return TongueSign(
                source="dataset_selected", ref=match.get("ref"),
                labels=match.get("labels", labels), dataset=match.get("dataset"),
            )
    return TongueSign(source="rule_generated", labels=labels)


def tongue_matches_natures(labels: List[str], natures: List[str]) -> bool:
    """象-证一致 check: do the tongue labels include at least one sign expected by
    the pattern's natures (or is it a normal tongue for a mild pattern)?"""
    if not natures:
        return True
    expected: set = set()
    for nat in natures:
        expected |= set(mappings.NATURE_TO_TONGUE.get(nat, []))
    labset = set(labels or [])
    if not labset:
        return False
    # Fold coating synonyms.
    labset |= {tongue.canonical_label(x) for x in labset}
    return bool(expected & labset)
