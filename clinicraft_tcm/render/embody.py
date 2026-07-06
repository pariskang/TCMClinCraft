"""Headless embodiment / rendering (§3.4, L3).

Maps a case's grounded 证象 to renderable descriptors: avatar parameters for
面色/神态/姿态, a tongue-image reference for ``inspect_tongue``, and voice tags for
``listen_voice``.  The core renderer is *headless* — it returns structured
descriptors + asset references (no game engine required), which is all the
observation-action loop needs.  Godot/Unity/UE5+MetaHuman back-ends (Tier A/B,
§11) consume the same descriptors.

Every AI-generated asset carries an explicit AIGC label + provenance metadata
(§9.5, GB 45438-2025 / 人工智能生成合成内容标识办法).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from clinicraft_tcm.render.aigc import aigc_metadata
from clinicraft_tcm.schemas import ZhengXiang


@dataclass
class AvatarParams:
    """Descriptors a rendering back-end turns into a MetaHuman / sprite."""

    complexion: str = ""       # 面色 (五色 + 光泽)
    complexion_rgb: str = ""   # coarse colour hint for a headless renderer
    shen: str = ""             # 神态
    posture: str = ""          # 姿态
    expression: str = ""
    aigc: Dict[str, object] = field(default_factory=dict)


_COMPLEXION_RGB = {
    "㿠白": "#EDE8E0", "淡白": "#E7DCCB", "萎黄": "#D8C98A", "面赤": "#C86B5A",
    "颧红": "#C77", "青紫": "#7A6E8C", "黧黑": "#5B5048", "面色如常": "#E3C7A8",
}


class Embodiment:
    def __init__(self, tongue_library=None) -> None:
        self.tongue_library = tongue_library

    def avatar(self, zx: ZhengXiang) -> AvatarParams:
        rgb = ""
        for key, val in _COMPLEXION_RGB.items():
            if key in (zx.complexion or ""):
                rgb = val
                break
        return AvatarParams(
            complexion=zx.complexion, complexion_rgb=rgb or _COMPLEXION_RGB["面色如常"],
            shen=zx.shen, posture=zx.posture,
            expression=("疲惫少神" if zx.shen == "少神" else "神清"),
            aigc=aigc_metadata("avatar", derived_from="ZhengXiangEngine"),
        )

    def tongue_asset(self, zx: ZhengXiang) -> Dict[str, object]:
        """Return the ``inspect_tongue`` payload: prefer a real image, else labels."""
        t = zx.tongue
        payload: Dict[str, object] = {
            "labels": t.labels, "source": t.source, "dataset": t.dataset,
        }
        if t.ref:
            payload["tongue_image"] = t.ref
            payload["aigc"] = aigc_metadata("tongue_image", derived_from=t.dataset or "tongue_lib",
                                            synthetic=(t.source == "rule_generated"))
        else:
            payload["rendered"] = f"舌象渲染：{'、'.join(t.labels)}"
            payload["aigc"] = aigc_metadata("tongue_image", derived_from="rule_generated", synthetic=True)
        return payload

    def voice_tags(self, zx: ZhengXiang) -> List[str]:
        tags = []
        if zx.voice:
            tags.append(zx.voice)
        if zx.breath:
            tags.append(zx.breath)
        return tags
