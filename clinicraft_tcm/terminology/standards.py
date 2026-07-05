"""Registry of the terminology standards the benchmark aligns to, and the hook
for wiring in the licensed / national-standard controlled-term tables (§9.4).

The full GB/T term catalogues are Chinese national standards and cannot be
redistributed inside this Apache-2.0 harness.  Institutions that hold the
standards drop machine-readable term tables into ``resources/terminology/`` and
:class:`ControlledVocabulary` loads them; absent that, the harness falls back to
the shipped pattern-element vocabulary (:mod:`clinicraft_tcm.terminology.vocab`)
so pattern-element F1 still works.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class Standard:
    code: str
    title: str
    scope: str
    term_count: Optional[int] = None
    redistributable: bool = False
    note: str = ""


# The standards the benchmark's terminology layer aligns to.
STANDARDS: Dict[str, Standard] = {
    "GB/T 16751.1-2023": Standard(
        "GB/T 16751.1-2023", "中医临床诊疗术语·疾病部分", "疾病 (diseases)",
        term_count=1369, redistributable=False,
    ),
    "GB/T 16751.2-2021": Standard(
        "GB/T 16751.2-2021", "中医临床诊疗术语·证候部分", "证候 (syndromes)",
        term_count=2060, redistributable=False,
        note="Primary controlled vocabulary for submit_pattern scoring.",
    ),
    "GB/T 16751.3-2023": Standard(
        "GB/T 16751.3-2023", "中医临床诊疗术语·治法部分", "治法 (treatment principles)",
        term_count=1276, redistributable=False,
    ),
    "GB/T 15657-2021": Standard(
        "GB/T 15657-2021", "中医病证分类与代码", "疾病/证候分类与代码",
        redistributable=False,
    ),
    "GB/T 46940-2025": Standard(
        "GB/T 46940-2025", "中医临床术语系统分类框架", "术语系统分类框架",
        redistributable=False,
    ),
    "ICD-11 Ch.26": Standard(
        "ICD-11 Ch.26", "ICD-11 Traditional Medicine Module 1", "传统医学 disorders/patterns",
        redistributable=True,
        note="WHO ICD-11 is queryable via the public ICD-API (registration required).",
    ),
    "GB/T 42460-2023": Standard(
        "GB/T 42460-2023", "信息安全技术 个人信息去标识化效果评估指南", "去标识化 (de-identification)",
        redistributable=False, note="Governance (§9.2).",
    ),
}


class ControlledVocabulary:
    """Loads a licensed term table if present; otherwise degrades gracefully."""

    def __init__(self, resources_dir: Optional[str] = None) -> None:
        self.resources_dir = resources_dir
        self._syndromes: Optional[set] = None
        self._principles: Optional[set] = None
        if resources_dir:
            self._load(resources_dir)

    def _load(self, resources_dir: str) -> None:
        syn_path = os.path.join(resources_dir, "terminology", "gbt16751_2_syndromes.json")
        if os.path.exists(syn_path):
            with open(syn_path, "r", encoding="utf-8") as fh:
                self._syndromes = set(json.load(fh))
        prin_path = os.path.join(resources_dir, "terminology", "gbt16751_3_principles.json")
        if os.path.exists(prin_path):
            with open(prin_path, "r", encoding="utf-8") as fh:
                self._principles = set(json.load(fh))

    @property
    def has_syndrome_table(self) -> bool:
        return self._syndromes is not None

    def is_valid_syndrome(self, term: str) -> Optional[bool]:
        """Returns True/False against the licensed table, or None if unavailable."""
        if self._syndromes is None:
            return None
        return term in self._syndromes

    def is_valid_principle(self, term: str) -> Optional[bool]:
        if self._principles is None:
            return None
        return term in self._principles
