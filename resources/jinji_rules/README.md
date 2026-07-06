# jinji_rules/ — 配伍禁忌 / 妊娠 / 毒性 / 病证结合 (shipped in full)

Public-domain / pharmacopoeia-sourced rule **content**, exported from
`clinicraft_tcm/verifier/safety_data.py` (the code is the source of truth; these JSON are a readable mirror):

| file | rule |
|---|---|
| `shiba_fan.json` | 十八反 (乌头/甘草/藜芦 groups) |
| `shijiu_wei.json` | 十九畏 pairs |
| `pregnancy.json` | 妊娠禁用 / 慎用 |
| `toxic_herbs.json` | 有毒中药 炮制/煎服/剂量上限 (附子先煎, 马钱子…) |
| `aristolochic_acid.json` | 马兜铃酸肾毒中药 (关木通…) |
| `decoction_methods.json` | 先煎/后下/包煎/烊化/冲服/另煎 |
| `herb_drug_interactions.json` | 中西药相互作用 |
| `western_red_flags.json` | 西医急症红旗 → 转诊指征 (病证结合) |

Regenerate: re-run the export snippet in the repo history, or edit `safety_data.py` (authoritative).
