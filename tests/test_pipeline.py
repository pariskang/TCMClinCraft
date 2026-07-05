"""Pipeline — ingest → package → load → qc round-trip, and consensus."""

import os

from clinicraft_tcm import caseio
from clinicraft_tcm.schemas import PatternElements
from pipeline.consensus.consensus import ExpertAnnotation, aggregate
from pipeline.ingest.pipeline import ingest_records
from pipeline.ingest.synthetic import synthetic_records
from pipeline.qc.checks import qc_case


def test_ingest_and_qc_roundtrip(tmp_path):
    out = str(tmp_path / "cases")
    n = ingest_records("synthetic", out, n=5)
    assert n == 5
    # every packaged case loads and passes QC
    from clinicraft_tcm.runner import discover_cases
    dirs = discover_cases(out)
    assert len(dirs) == 5
    for d in dirs:
        case, presentation, rubric = caseio.load_case(d)
        report = qc_case(case, presentation, rubric)
        assert report["passed"], f"{case.case_id}: {report['checks']}"


def test_synthetic_has_paired_cases():
    recs = {r["case_id"]: r for r in synthetic_records(5)}
    assert "TCM-SPLEEN-00761" in recs and "TCM-SPLEEN-00762" in recs
    assert recs["TCM-SPLEEN-00761"]["paired_case_id"] == "TCM-SPLEEN-00762"
    # same disease, different pattern
    assert recs["TCM-SPLEEN-00761"]["disease_cn"] == recs["TCM-SPLEEN-00762"]["disease_cn"]
    assert recs["TCM-SPLEEN-00761"]["consensus_pattern"] != recs["TCM-SPLEEN-00762"]["consensus_pattern"]


def test_consensus_acceptable_set():
    anns = [
        ExpertAnnotation("e1", patterns=["脾肾阳虚证"], pattern_elements=PatternElements(location=["脾", "肾"], nature=["阳虚"])),
        ExpertAnnotation("e2", patterns=["脾肾阳虚证"], pattern_elements=PatternElements(location=["脾", "肾"], nature=["阳虚"])),
        ExpertAnnotation("e3", patterns=["脾阳虚证"], pattern_elements=PatternElements(location=["脾"], nature=["阳虚"])),
    ]
    gold, report = aggregate(anns)
    assert "脾肾阳虚证" in gold.acceptable_patterns
    assert report.n_experts == 3
    assert 0.0 <= report.fleiss_like_kappa <= 1.0


def test_caseio_save_load(tmp_path, spleen_case, presentation, spleen_rubric):
    d = str(tmp_path / "c")
    os.makedirs(d, exist_ok=True)
    caseio.save_case(spleen_case, presentation, spleen_rubric, d)
    case2, pres2, rub2 = caseio.load_case(d)
    assert case2.case_id == spleen_case.case_id
    assert case2.gtg_tcm.acceptable_patterns == spleen_case.gtg_tcm.acceptable_patterns
    assert pres2 == presentation
