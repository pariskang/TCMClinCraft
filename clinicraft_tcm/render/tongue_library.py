"""Tongue-image library adapter (TonguExpert / TCM-Tongue).

The library is described by a JSON manifest at
``resources/tongue_lib/manifest.json`` — a list of records
``{"ref": <path/id>, "labels": [...], "dataset": "TCM-Tongue"|"TonguExpert"}``.
Real datasets are *not* redistributed here (see ``resources/tongue_lib/README.md``
for licensing); the shipped manifest carries label-only placeholder records so the
grounding/selection pipeline runs, and institutions point ``ref`` at the real
image files after obtaining them.
"""

from __future__ import annotations

import json
import os
from typing import Dict, List, Optional


class TongueLibrary:
    def __init__(self, records: Optional[List[Dict]] = None) -> None:
        self.records: List[Dict] = records or []

    @classmethod
    def from_manifest(cls, path: str) -> "TongueLibrary":
        if not os.path.exists(path):
            return cls([])
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return cls(data.get("records", data) if isinstance(data, dict) else data)

    def find_by_labels(self, labels: List[str], seed: int = 0) -> Optional[Dict]:
        """Return the record with the highest label overlap; ties broken by seed."""
        want = set(labels)
        scored = []
        for rec in self.records:
            have = set(rec.get("labels", []))
            overlap = len(want & have)
            if overlap:
                scored.append((overlap, len(have), rec))
        if not scored:
            return None
        scored.sort(key=lambda x: (x[0], -x[1]), reverse=True)
        best = [s for s in scored if s[0] == scored[0][0]]
        return best[seed % len(best)][2]

    def __len__(self) -> int:
        return len(self.records)
