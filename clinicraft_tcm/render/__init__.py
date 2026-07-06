"""Headless embodiment/rendering + AIGC labelling (L3)."""

from clinicraft_tcm.render.aigc import aigc_metadata, visible_caption
from clinicraft_tcm.render.embody import AvatarParams, Embodiment
from clinicraft_tcm.render.tongue_library import TongueLibrary

__all__ = ["Embodiment", "AvatarParams", "TongueLibrary", "aigc_metadata", "visible_caption"]
