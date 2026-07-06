# avatars/

Optional patient-avatar assets for Tier-A (Godot/Unity) / Tier-B (UE5 + MetaHuman + Audio2Face) rendering
back-ends. The headless renderer (`clinicraft_tcm/render/embody.py`) needs none of these — it emits avatar
*descriptors* (面色 RGB, 神态, 姿态) that a back-end turns into a character. All generated avatars must carry
an AIGC label (`render/aigc.py`).
