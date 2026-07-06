"""Stage 5 — 具身化渲染编排 (§6 阶段5).

Turns a grounded world config into renderable descriptors (avatar / tongue asset /
voice) with AIGC labelling, so the packaged case is directly playable in the
headless environment (and by Godot/Unity/UE5 back-ends).
"""

from __future__ import annotations

from typing import Dict

from clinicraft_tcm.render import Embodiment
from clinicraft_tcm.schemas import WorldConfig


def embody_world(world: WorldConfig, tongue_library=None) -> Dict:
    emb = Embodiment(tongue_library=tongue_library)
    zx = world.zheng_xiang
    return {
        "avatar": emb.avatar(zx).__dict__,
        "tongue_asset": emb.tongue_asset(zx),
        "voice_tags": emb.voice_tags(zx),
    }
