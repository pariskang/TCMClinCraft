"""Load / save playable case scripts (appendix D layout).

A packaged case directory contains::

    <case_id>/
      presentation.md        # patient-facing 主诉 (the only visible file)
      world_config.yaml      # case_id, source, strata, world_config (证象/复诊/seed/patient)
      gtg_tcm.json           # expert-consensus gold standard
      tests/rubric.json      # hidden rubric
      resources/             # 舌图 / 脉波 / avatars
      oracle/                # 名医实际辨治 (optional, upper-bound reference)

``load_case`` assembles a :class:`TCMCase`; a single ``case.json`` (full TCMCase)
is also supported.
"""

from __future__ import annotations

import json
import os
from typing import Optional, Tuple

import yaml

from clinicraft_tcm.schemas import (
    CompletenessCheck,
    GoldStandard,
    Rubric,
    ScoreFormula,
    TCMCase,
)
from clinicraft_tcm.serde import from_dict, to_dict


def _read_text(path: str) -> str:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            return fh.read()
    return ""


def load_case(case_dir: str) -> Tuple[TCMCase, str, Rubric]:
    """Return (case, presentation_markdown, rubric)."""
    single = os.path.join(case_dir, "case.json")
    if os.path.exists(single):
        with open(single, "r", encoding="utf-8") as fh:
            case = from_dict(TCMCase, json.load(fh))
    else:
        wc_path = os.path.join(case_dir, "world_config.yaml")
        with open(wc_path, "r", encoding="utf-8") as fh:
            meta = yaml.safe_load(fh) or {}
        gtg_path = os.path.join(case_dir, "gtg_tcm.json")
        if os.path.exists(gtg_path):
            with open(gtg_path, "r", encoding="utf-8") as fh:
                meta["gtg_tcm"] = json.load(fh)
        case = from_dict(TCMCase, meta)

    presentation = _read_text(os.path.join(case_dir, case.presentation_md_ref))
    rubric = load_rubric(os.path.join(case_dir, "tests", "rubric.json"), case)
    return case, presentation, rubric


def load_rubric(path: str, case: Optional[TCMCase] = None) -> Rubric:
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            return from_dict(Rubric, json.load(fh))
    # Default rubric derived from the case if none is packaged.
    cid = case.case_id if case else "UNKNOWN"
    return Rubric(case_id=cid, completeness_check=CompletenessCheck(), score_formula=ScoreFormula())


def save_case(case: TCMCase, presentation: str, rubric: Rubric, case_dir: str) -> None:
    os.makedirs(os.path.join(case_dir, "tests"), exist_ok=True)
    os.makedirs(os.path.join(case_dir, "resources"), exist_ok=True)
    os.makedirs(os.path.join(case_dir, "oracle"), exist_ok=True)

    d = to_dict(case)
    gtg = d.pop("gtg_tcm", {})
    with open(os.path.join(case_dir, "world_config.yaml"), "w", encoding="utf-8") as fh:
        yaml.safe_dump(d, fh, allow_unicode=True, sort_keys=False)
    with open(os.path.join(case_dir, "gtg_tcm.json"), "w", encoding="utf-8") as fh:
        json.dump(gtg, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(case_dir, case.presentation_md_ref), "w", encoding="utf-8") as fh:
        fh.write(presentation)
    with open(os.path.join(case_dir, "tests", "rubric.json"), "w", encoding="utf-8") as fh:
        json.dump(to_dict(rubric), fh, ensure_ascii=False, indent=2)
