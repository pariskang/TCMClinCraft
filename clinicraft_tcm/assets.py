"""Resource resolution & loaders (formula DB, tongue library, jinji rules).

Locates the repo ``resources/`` tree relative to the package and provides typed
loaders.  All loaders degrade gracefully when an asset is absent so the harness
runs on a partial install.
"""

from __future__ import annotations

import json
import os
from functools import lru_cache
from typing import Dict, List, Optional

from clinicraft_tcm.render.tongue_library import TongueLibrary
from clinicraft_tcm.schemas import HerbSpec
from clinicraft_tcm.serde import from_dict


@lru_cache(maxsize=1)
def repo_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    cur = here
    for _ in range(6):
        if os.path.isdir(os.path.join(cur, "resources")) and os.path.exists(
            os.path.join(cur, "pyproject.toml")
        ):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return os.path.dirname(here)


def resources_dir() -> str:
    return os.path.join(repo_root(), "resources")


@lru_cache(maxsize=1)
def load_formula_db() -> Dict[str, Dict[str, object]]:
    """Return {formula_name: {"herbs": [HerbSpec-dict...], "signature": {...}}}."""
    path = os.path.join(resources_dir(), "formula_db", "formula_composition.json")
    out: Dict[str, Dict[str, object]] = {}
    from clinicraft_tcm.terminology.mappings import FORMULA_PATTERN_SEED
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        for name, spec in data.get("formulas", {}).items():
            out[name] = {"herbs": spec.get("herbs", []),
                         "signature": FORMULA_PATTERN_SEED.get(name, {})}
    # ensure seed formulas without composition still expose a signature
    for name, sig in FORMULA_PATTERN_SEED.items():
        out.setdefault(name, {"herbs": [], "signature": sig})
    return out


def formula_herbs(name: str) -> List[HerbSpec]:
    db = load_formula_db()
    spec = db.get(name)
    if not spec:
        return []
    return [from_dict(HerbSpec, h) for h in spec.get("herbs", [])]


def formula_signature_db() -> Dict[str, Dict[str, List[str]]]:
    """{formula: {"location": [...], "nature": [...]}} for 方证对应 scoring."""
    return {n: s["signature"] for n, s in load_formula_db().items() if s.get("signature")}


@lru_cache(maxsize=1)
def load_tongue_library() -> TongueLibrary:
    path = os.path.join(resources_dir(), "tongue_lib", "manifest.json")
    return TongueLibrary.from_manifest(path)
