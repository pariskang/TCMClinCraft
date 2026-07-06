"""AIGC content labelling (§9.5).

Every AI-generated / synthesized asset (病人化身, 舌象渲染, 语音) must carry an
explicit + implicit "AI 生成" mark with traceable metadata, per
《人工智能生成合成内容标识办法》 and GB 45438-2025.  This module produces the
metadata blob attached to each rendered asset and the visible watermark caption.
"""

from __future__ import annotations

from typing import Dict

AIGC_STANDARD = "GB 45438-2025 / 人工智能生成合成内容标识办法"
VISIBLE_MARK = "【AI生成】"


def aigc_metadata(asset_type: str, derived_from: str = "", synthetic: bool = True) -> Dict[str, object]:
    """Implicit (metadata) AIGC label attached to an asset."""
    return {
        "ai_generated": bool(synthetic),
        "content_type": asset_type,
        "generator": "CliniCraft-TCM ZhengXiang/Embodiment",
        "derived_from": derived_from,
        "standard": AIGC_STANDARD,
        "visible_mark": VISIBLE_MARK if synthetic else "",
    }


def visible_caption(base_caption: str, synthetic: bool = True) -> str:
    """Explicit visible AIGC watermark caption for a rendered asset."""
    return f"{VISIBLE_MARK}{base_caption}" if synthetic else base_caption
