"""Stage 3 — 证象接地 (§6 阶段3).

Applies the Zheng-Xiang engine to fill missing signs from the consensus pattern,
selects a tongue image from the library, tags provenance, and validates 象-证
consistency.  Returns the grounded world config + a consistency report.
"""

from __future__ import annotations

from typing import Optional, Tuple

from clinicraft_tcm.schemas import WorldConfig
from clinicraft_tcm.zheng_xiang import ZhengXiangEngine
from clinicraft_tcm.zheng_xiang.engine import ConsistencyReport


def ground_world(world: WorldConfig, tongue_library=None) -> Tuple[WorldConfig, ConsistencyReport]:
    engine = ZhengXiangEngine(tongue_library=tongue_library, seed=world.seed)
    grounded_zx = engine.ground(world.zheng_xiang)
    report = engine.check_consistency(grounded_zx)
    grounded = WorldConfig(
        seed=world.seed, zheng_xiang=grounded_zx,
        followups=world.followups, patient=world.patient,
    )
    return grounded, report
