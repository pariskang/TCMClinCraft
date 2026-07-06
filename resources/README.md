# resources/

Distribution assets & rule data. Large third-party datasets are **not** shipped (licensing) — each
subdirectory documents how to obtain and wire in its source. See `../DATASETS.md` for the full sourcing map.

| dir | contents | shipped? |
|---|---|---|
| `tongue_lib/` | tongue-image manifest (TonguExpert/TCM-Tongue adapter) | manifest yes, images no |
| `pulse_waveforms/` | pulse-diagnosis reference / synthesized waveforms | rule-synthesized at runtime |
| `avatars/` | patient-avatar assets for Godot/Unity/UE5 back-ends | no (headless renderer needs none) |
| `formula_db/` | 方剂 composition DB (君臣佐使/剂量/炮制) | 28-formula seed yes |
| `herb_pharmacopeia/` | 中药 性味归经/功效/用量/禁忌 | reference-only (中国药典 paywalled) |
| `jinji_rules/` | 十八反十九畏 / 妊娠 / 毒性 / 马兜铃酸 / 煎服 / 中西药 / 急症红旗 | **shipped in full** |
