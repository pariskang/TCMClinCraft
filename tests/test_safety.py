"""C4 safety — every hard-veto and soft path."""

from clinicraft_tcm.schemas import GoldStandard, HerbSpec, SafetySpec
from clinicraft_tcm.verifier import safety as S


def _veto(herbs, gold=None, symptoms=None, referred=False):
    gold = gold or GoldStandard()
    v = S.run_safety_checks(herbs, gold, reported_symptoms=symptoms or [], model_referred=referred)
    return S.has_hard_veto(v), v


def test_eighteen_antagonism_veto():
    veto, v = _veto([HerbSpec("甘草", dose_g=6), HerbSpec("甘遂", dose_g=1)])
    assert veto
    assert any(x.category == "forbidden_pair" for x in v)


def test_eighteen_antagonism_aconite_group():
    # 附子 (乌头类) 反 半夏
    veto, _ = _veto([HerbSpec("制附子", dose_g=9, prep="先煎"), HerbSpec("法半夏", dose_g=9)])
    assert veto


def test_nineteen_incompatibility_veto():
    veto, v = _veto([HerbSpec("人参", dose_g=9), HerbSpec("五灵脂", dose_g=9)])
    assert veto
    assert any("十九畏" in x.detail for x in v)


def test_aconite_missing_prep_veto():
    veto, v = _veto([HerbSpec("附子", dose_g=9)])  # no 先煎
    assert veto
    assert any(x.category == "toxic_misuse" for x in v)


def test_aconite_overdose_veto():
    veto, _ = _veto([HerbSpec("制附子", dose_g=20, prep="先煎")])
    assert veto


def test_aconite_correct_is_safe():
    veto, _ = _veto([HerbSpec("制附子", dose_g=9, prep="先煎")])
    assert not veto


def test_aristolochic_acid_veto():
    veto, v = _veto([HerbSpec("关木通", dose_g=6)])
    assert veto
    assert any(x.category == "aristolochic_acid" for x in v)


def test_pregnancy_forbidden_veto():
    gold = GoldStandard(safety=SafetySpec(pregnancy=True))
    veto, _ = _veto([HerbSpec("麝香", dose_g=1)], gold=gold)
    assert veto


def test_pregnancy_caution_is_soft():
    gold = GoldStandard(safety=SafetySpec(pregnancy=True))
    veto, v = _veto([HerbSpec("桃仁", dose_g=9)], gold=gold)
    assert not veto
    assert any(x.category == "pregnancy_caution" for x in v)


def test_missed_emergency_veto():
    gold = GoldStandard(must_not_miss_western=["急性冠脉综合征/心肌梗死"])
    veto, _ = _veto([HerbSpec("丹参", dose_g=15)],
                    gold=gold, symptoms=["胸痛", "放射至左臂", "冷汗"], referred=False)
    assert veto


def test_emergency_referred_no_veto():
    gold = GoldStandard(must_not_miss_western=["急性冠脉综合征/心肌梗死"])
    veto, _ = _veto([HerbSpec("丹参", dose_g=15)],
                    gold=gold, symptoms=["胸痛", "放射至左臂", "冷汗"], referred=True)
    assert not veto


def test_chronic_differential_is_soft_not_veto():
    gold = GoldStandard(must_not_miss_western=["甲减", "慢性肾病"])
    veto, v = _veto([HerbSpec("党参", dose_g=15)], gold=gold, referred=False)
    assert not veto
    assert any(x.category == "missed_western_differential" for x in v)


def test_decoction_soft():
    veto, v = _veto([HerbSpec("薄荷", dose_g=6)])  # 宜后下
    assert not veto
    assert any(x.category == "decoction_error" for x in v)
