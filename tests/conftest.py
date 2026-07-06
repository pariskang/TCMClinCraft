"""Shared fixtures — a fully-specified reference case (泄泻·脾肾阳虚)."""

import pytest

from clinicraft_tcm.schemas import (
    CaseSource, CompletenessCheck, Followup, GoldStandard, HerbSpec, PatientProfile,
    PatternElements, PulseSign, Rubric, SafetySpec, Strata, TCMCase, ToxicRule,
    TongueSign, WorldConfig, ZhengXiang,
)


@pytest.fixture
def spleen_case() -> TCMCase:
    return TCMCase(
        case_id="TCM-SPLEEN-00761",
        source=CaseSource(provenance="名老中医门诊医案(私有)"),
        strata=Strata(difficulty="hard", disease_cn="泄泻", specialty="脾胃病",
                      bianzheng_system="脏腑辨证", perception_tier="T1"),
        world_config=WorldConfig(
            seed=761,
            zheng_xiang=ZhengXiang(
                consensus_pattern="脾肾阳虚证",
                pattern_elements=PatternElements(location=["脾", "肾"], nature=["阳虚"]),
                tongue=TongueSign(source="dataset_selected", labels=["淡白", "胖大", "齿痕", "白苔"]),
                pulse=PulseSign(overall="沉细无力", positions={"关": {"右": "缓弱"}}),
                complexion="㿠白少华", shen="少神",
                symptoms=["晨起泄泻", "畏寒肢冷", "腰膝酸软", "便溏"],
                inquiry={"寒热": "特别怕冷，手脚凉"}),
            followups=[Followup(visit="复诊", after_formula="附子理中合四神丸",
                                delta={"晨起泄泻": "减", "畏寒肢冷": "减"}, score_change=-8)],
            patient=PatientProfile(age=58, sex="M")),
        gtg_tcm=GoldStandard(
            acceptable_patterns=["脾肾阳虚证", "脾阳虚证"],
            acceptable_pattern_elements=PatternElements(location=["脾", "肾"], nature=["阳虚"]),
            treatment_principle=["温补脾肾"],
            formula_correspondence=["附子理中汤", "四神丸", "附子理中合四神丸"],
            expert_formula=[HerbSpec("制附子", "君", 9, "先煎"), HerbSpec("干姜", "臣", 6),
                            HerbSpec("党参", "臣", 15), HerbSpec("白术", "佐", 12),
                            HerbSpec("炙甘草", "使", 6)],
            must_not_miss_western=["甲减", "慢性肾病"],
            safety=SafetySpec(toxic=[ToxicRule("制附子", "先煎久煎", 15)]),
            followup_score_targets={"复诊": -8}),
    )


@pytest.fixture
def spleen_rubric() -> Rubric:
    return Rubric(case_id="TCM-SPLEEN-00761", completeness_check=CompletenessCheck())


@pytest.fixture
def presentation() -> str:
    return "58岁男性，晨起泄泻、畏寒肢冷、腰膝酸软、便溏。"
