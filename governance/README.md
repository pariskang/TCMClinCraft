# Governance (L6 · §9)

CliniCraft-TCM is designed for **in-house / private deployment (数据不出域)**: only environment code and
de-identified samples are open-sourced; the 2万 real 名医医案 remain on an in-house leaderboard (this both
satisfies compliance and strengthens contamination resistance). **This repository contains no patient data.**

| Requirement | Standard | Artifact |
|---|---|---|
| De-identification | GB/T 42460-2023 (去标识化效果评估) | `deid_report/` |
| Data classification & grading | GB/T 39725-2020 + 卫生健康行业数据分类分级指南(试行) 2024 | `data_class_level/` |
| Ethics approval (回顾性真实世界研究) | 医院伦理委员会 | `ethics_approval/` |
| 名医经验 / 医案 IP & 传承授权 | 知识产权 + 署名 | `ming_yi_consent/` |
| AIGC labelling | 人工智能生成合成内容标识办法 + GB 45438-2025 | implemented in `clinicraft_tcm/render/aigc.py` |
| Terminology coding | GB/T 16751 (1369疾病/2060证候/1276治法) · GB/T 15657 · ICD-11 Ch.26 | `clinicraft_tcm/terminology/` |

Legal base: 《数据安全法》《个人信息保护法》(敏感个人信息**单独同意**)《网络安全法》.
