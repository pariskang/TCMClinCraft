"""Stage 7 — quality control & validity (§6 阶段7, §10).

Automated gates:
  * schema round-trip
  * terminology coverage of pattern elements
  * 象-证一致 (tongue/pulse consistent with the consensus pattern)
  * replay determinism (same seed + deterministic agent → identical trace)
  * validity: oracle scores high, nop ≈ 0 (上下界自证)
"""

from __future__ import annotations

import json
from typing import Dict

from clinicraft_tcm.agents import NopAgent, OracleAgent
from clinicraft_tcm.runner import run_case
from clinicraft_tcm.schemas import Rubric, TCMCase
from clinicraft_tcm.serde import from_dict, to_dict
from clinicraft_tcm.zheng_xiang import ZhengXiangEngine
from pipeline.bianzheng_annotate.annotate import normalize_elements

ORACLE_MIN = 70.0
NOP_MAX = 10.0


def qc_case(case: TCMCase, presentation: str, rubric: Rubric) -> Dict:
    checks: Dict[str, Dict] = {}

    # 1. schema round-trip
    try:
        rt = from_dict(TCMCase, to_dict(case))
        checks["schema_roundtrip"] = {"ok": rt.case_id == case.case_id}
    except Exception as e:
        checks["schema_roundtrip"] = {"ok": False, "error": str(e)}

    # 2. terminology coverage
    aqc = normalize_elements(case.gtg_tcm.acceptable_pattern_elements)
    checks["terminology_coverage"] = {
        "ok": aqc.coverage >= 0.8, "coverage": aqc.coverage,
        "oov_location": aqc.oov_location, "oov_nature": aqc.oov_nature,
    }

    # 3. 象-证一致
    engine = ZhengXiangEngine(seed=case.world_config.seed)
    grounded = engine.ground(case.world_config.zheng_xiang)
    cons = engine.check_consistency(grounded)
    checks["zheng_xiang_consistency"] = {"ok": cons.consistent, "issues": cons.issues}

    # 4. replay determinism (oracle twice)
    t1 = run_case(case, presentation, rubric, OracleAgent()).trace.to_json()
    t2 = run_case(case, presentation, rubric, OracleAgent()).trace.to_json()
    checks["replay_determinism"] = {"ok": t1 == t2}

    # 5. validity — oracle high / nop low
    oracle_final = run_case(case, presentation, rubric, OracleAgent(),
                            perception_mode="frame_stream").scorecard.final
    nop_final = run_case(case, presentation, rubric, NopAgent(),
                         perception_mode="frame_stream").scorecard.final
    checks["validity_oracle_high"] = {"ok": oracle_final >= ORACLE_MIN, "oracle_final": oracle_final}
    checks["validity_nop_zero"] = {"ok": nop_final <= NOP_MAX, "nop_final": nop_final}

    critical = ["schema_roundtrip", "zheng_xiang_consistency", "replay_determinism",
                "validity_oracle_high", "validity_nop_zero"]
    passed = all(checks[c]["ok"] for c in critical)
    return {"case_id": case.case_id, "passed": passed, "checks": checks}
