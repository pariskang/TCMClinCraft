"""Stage 6 — package a fully-processed case into a playable case directory (§6)."""

from __future__ import annotations

import os
from typing import Optional

from clinicraft_tcm.caseio import save_case
from clinicraft_tcm.schemas import Rubric, TCMCase
from pipeline.package.rubric_gen import generate_rubric


def default_presentation(case: TCMCase) -> str:
    zx = case.world_config.zheng_xiang
    pt = case.world_config.patient
    sym = "、".join(zx.symptoms) if zx.symptoms else "身体不适"
    return (
        f"# 患者主诉（presentation）\n\n"
        f"- 基本信息：{pt.age or '?'}岁，{'男' if pt.sex=='M' else '女' if pt.sex=='F' else '?'}\n"
        f"- 就诊：{'初诊'}\n"
        f"- 主诉：{sym}\n\n"
        f"> 说明：这是患者可见的主诉侧信息。舌象/脉象/面色/神态需由医生主动『望闻问切』获取。\n"
    )


def package_case(case: TCMCase, out_root: str, presentation: Optional[str] = None,
                 rubric: Optional[Rubric] = None) -> str:
    """Write the case under ``out_root/<disease>/<case_id>/`` and return the path."""
    disease = case.strata.disease_cn or "未分类"
    case_dir = os.path.join(out_root, disease, case.case_id)
    os.makedirs(case_dir, exist_ok=True)
    presentation = presentation or default_presentation(case)
    rubric = rubric or generate_rubric(case)
    save_case(case, presentation, rubric, case_dir)
    return case_dir
