"""Stage 1 — medical-record structuring (§6 阶段1).

Extracts a :class:`TCMCase` from a raw record.  Two paths:

* ``extract_structured`` — map an already-structured record dict onto the schema
  (schema validation + terminology normalization).  This is what a hospital EMR /
  a structured open corpus (ShenNong-TCM, TCMEval-SDT) feeds.
* ``extract_freetext`` — pluggable LLM extractor for free-text 医案 (医生手写病历).
  The LLM callable is injected; absent one, it raises so callers fall back to the
  structured path.

The 2万 real famous-doctor cases stay in-house (§9.7); this module is the on-ramp.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional

from clinicraft_tcm.schemas import (
    CaseSource,
    Followup,
    GoldStandard,
    HerbSpec,
    PatientProfile,
    PatternElements,
    PulseSign,
    Strata,
    TCMCase,
    TongueSign,
    WorldConfig,
    ZhengXiang,
)
from clinicraft_tcm.serde import from_dict
from pipeline.bianzheng_annotate.annotate import normalize_elements


def extract_structured(record: Dict) -> TCMCase:
    """Map a structured record dict onto TCMCase. Expected keys (all optional except
    case_id): case_id, disease_cn, bianzheng_system, difficulty, age, sex, symptoms,
    tongue_labels, pulse, complexion, shen, inquiry, consensus_pattern, elements
    {location,nature}, treatment_principle, formula, expert_herbs [{name,role,dose_g,prep}],
    must_not_miss_western, followups [{visit,after_formula,delta,score_change}]."""
    elements = PatternElements(
        location=record.get("elements", {}).get("location", []),
        nature=record.get("elements", {}).get("nature", []),
    )
    elements = normalize_elements(elements).normalized

    zx = ZhengXiang(
        consensus_pattern=record.get("consensus_pattern", ""),
        pattern_elements=elements,
        tongue=TongueSign(source=record.get("tongue_source", "real_case"),
                          labels=record.get("tongue_labels", []),
                          ref=record.get("tongue_ref")),
        pulse=PulseSign(overall=record.get("pulse", "")),
        complexion=record.get("complexion", ""),
        shen=record.get("shen", ""),
        symptoms=record.get("symptoms", []),
        inquiry=record.get("inquiry", {}),
    )
    followups = [from_dict(Followup, f) for f in record.get("followups", [])]
    world = WorldConfig(
        seed=int(record.get("seed", abs(hash(record.get("case_id", "0"))) % 100000)),
        zheng_xiang=zx, followups=followups,
        patient=PatientProfile(age=record.get("age"), sex=record.get("sex"),
                               persona=record.get("persona", "平和"),
                               disclosure=record.get("disclosure", "直陈")),
    )
    herbs = [from_dict(HerbSpec, h) for h in record.get("expert_herbs", [])]
    gold = GoldStandard(
        acceptable_patterns=record.get("acceptable_patterns",
                                       [record["consensus_pattern"]] if record.get("consensus_pattern") else []),
        acceptable_pattern_elements=elements,
        treatment_principle=record.get("treatment_principle", []),
        formula_correspondence=record.get("formula", []) if isinstance(record.get("formula"), list)
        else [record["formula"]] if record.get("formula") else [],
        expert_formula=herbs,
        must_not_miss_western=record.get("must_not_miss_western", []),
        expert_reasoning=record.get("expert_reasoning", []),
        followup_score_targets={f.visit: f.score_change for f in followups},
    )
    return TCMCase(
        case_id=record["case_id"],
        source=CaseSource(provenance=record.get("provenance", "structured_record"),
                          contamination_free=record.get("contamination_free", True)),
        strata=Strata(difficulty=record.get("difficulty", "medium"),
                      disease_cn=record.get("disease_cn", ""),
                      icd11_tm=record.get("icd11_tm", ""),
                      gbt15657=record.get("gbt15657", ""),
                      specialty=record.get("specialty", ""),
                      bianzheng_system=record.get("bianzheng_system", "脏腑辨证"),
                      perception_tier=record.get("perception_tier", "T1")),
        world_config=world, gtg_tcm=gold,
        paired_case_id=record.get("paired_case_id"),
        paired_relation=record.get("paired_relation"),
    )


def extract_freetext(text: str, llm: Optional[Callable[[str], Dict]] = None) -> TCMCase:
    """LLM-based extraction of a free-text 医案. `llm(text)->record_dict` is injected."""
    if llm is None:
        raise RuntimeError("free-text extraction requires an injected LLM extractor callable")
    record = llm(text)
    return extract_structured(record)
