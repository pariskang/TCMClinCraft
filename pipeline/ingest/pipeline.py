"""Ingestion orchestration (§6 阶段1–3,6): raw records → playable case scripts.

Runs each record through: extract → normalize/annotate → 证象接地 (ground) →
package (with generated rubric).  Input is either a directory of JSON records or,
when the directory is absent/empty or equals the literal ``synthetic``, the
built-in synthetic generator.
"""

from __future__ import annotations

import glob
import json
import os
from typing import List, Optional

from clinicraft_tcm import assets
from clinicraft_tcm.schemas import TCMCase, WorldConfig
from pipeline.ingest.extract import extract_structured
from pipeline.ingest.synthetic import synthetic_records
from pipeline.package.package import package_case
from pipeline.zx_ground.ground import ground_world


def _load_records(in_dir: str, n: int) -> List[dict]:
    if not in_dir or in_dir == "synthetic" or not os.path.isdir(in_dir):
        return synthetic_records(n)
    files = sorted(glob.glob(os.path.join(in_dir, "*.json")))
    records = []
    for f in files[:n] if n else files:
        with open(f, "r", encoding="utf-8") as fh:
            records.append(json.load(fh))
    if not records:
        return synthetic_records(n)
    return records


def ingest_one(record: dict, out_root: str, tongue_library=None) -> str:
    case = extract_structured(record)
    grounded, _report = ground_world(case.world_config, tongue_library=tongue_library)
    case.world_config = grounded
    return package_case(case, out_root)


def ingest_records(in_dir: str, out_dir: str, n: int = 300, strata: str = "balanced") -> int:
    tongue_library = assets.load_tongue_library()
    records = _load_records(in_dir, n)
    count = 0
    for rec in records:
        try:
            ingest_one(rec, out_dir, tongue_library=tongue_library)
            count += 1
        except Exception as e:  # keep going; log to stderr
            import sys
            print(f"[ingest] skip {rec.get('case_id','?')}: {e}", file=sys.stderr)
    return count
