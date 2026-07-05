# DATASETS.md — Open-Source Sourcing Map for CliniCraft-TCM v4

> Result of a deep, adversarially-verified survey of open datasets/standards that can realize the
> CliniCraft-TCM v4 benchmark. Each entry records **access** (can you actually get it) and **license**
> (can you *ship* it in an Apache-2.0 harness vs only *reference* it) — the two facts that gate whether a
> component is buildable today. "Shippable" = redistributable inside this repo; "Reference-only" = wire it
> in after the user obtains it under its own terms.

## 0. Executive summary — what is buildable today

| Component | Buildable now from open data? | Primary open source | Ship or reference |
|---|---|---|---|
| **Tongue library (望舌)** | ✅ Yes | **TCM-Tongue** (arXiv:2507.18288, 6719 imgs, 20 classes) — **CC0** | Shippable (via adapter/manifest) |
| **Pulse (切脉)** | ⚠️ Rule-based only | No open *cun-guan-chi* 28-pulse corpus is redistributable → **rule synthesis** (shipped) | Reference-only datasets |
| **Cases / EMR (医案)** | ⚠️ Partial | ShenNong-TCM (Apache-2.0), TCMEval-SDT (CC-BY-4.0), MTCMB (CC-BY-4.0); **real 名医 cases stay private** | Structure shippable; 名医医案 in-house |
| **Terminology (辨证)** | ✅ Element vocab shipped; GB/T gated | ICD-11 Ch.26 (CC BY-ND IGO) + shipped 证候要素 vocab; GB/T 16751.* licensed | Element vocab shippable; GB/T reference-only |
| **Formula DB (方剂)** | ✅ Seed shipped; large DBs open | Shipped 28-formula seed; TCMSP (ODbL), ETCM, TCMBank (CC-BY) for scale | Shippable seed + reference-only scale |
| **Herb pharmacopoeia (中药)** | ⚠️ Partial | SymMap (CC-BY-NC-ND), TCMBank; 《中国药典》 paywalled | Reference-only |
| **Safety rules (十八反…)** | ✅ Yes | Public-domain classical rule content — **shipped in full** | Shippable |
| **Harness / baselines** | ✅ Yes | Inspect, lm-eval, AgentClinic, AI-Hospital (all MIT/Apache) | Reference architecture |

**Bottom line.** Everything except (a) a real *cun-guan-chi* pulse corpus and (b) real famous-doctor case
trajectories is sourceable from open data today. Those two gaps are covered by the **rule-based pulse
engine** and the **synthetic case generator** shipped here; the 2万 private 名医医案 remain the in-house,
contamination-free leaderboard substrate (§9.7 of the protocol).

---

## 1. Tongue images (望舌) — the flagship shippable modality

| Dataset | Size / labels | Access | License | Verdict |
|---|---|---|---|---|
| **TCM-Tongue** (`btbuIntelliSense/Intelligent-tongue-diagnosis-detection-dataset`, arXiv:2507.18288) | 6,719 imgs, **20 pathology classes** (COCO/YOLO/VOC), physician-double-verified | Open — [Dryad mirror](https://datadryad.org/dataset/doi:10.5061/dryad.1c59zw48r) | **CC0-1.0** (confirmed) | **★ SHIP.** The default tongue library. |
| **TonguExpert** (Phenomics 2025) | 5,992 imgs + ~697 phenotypes | Open download (~302 MB) | **License UNKNOWN** | Reference *schema* only; do **not** redistribute images. |
| BioHit `TongeImageDataset` | 300 imgs + segmentation masks | Open (GitHub/Kaggle) | Unspecified | Reference-only (segmentation front-end). |
| `clearhanhui/biyesheji` (tooth-marked) | ~1,268 imgs, 齿痕 binary | Open (Kaggle) | Unspecified | Reference-only. |
| CMU-Hospital tongue-feature (PLOS ONE 2024) | 裂纹/齿痕/厚苔/黄苔 | Request | Not for release | Reference-only. |
| TongueNet (Front. Physiol. 2025) | multi-label | Private | Annotations not released | Reference-only. |

**TCM-Tongue → CliniCraft label map** (see `resources/tongue_lib/manifest.json`): `健康舌→淡红/薄白,
剥苔舌→剥落, 红舌→红, 紫舌→青紫, 胖大舌→胖大, 瘦舌→瘦薄, 红点舌→点刺, 裂纹舌→裂纹, 齿痕舌→齿痕,
白苔→白苔, 黄苔→黄苔, 黑苔→黑苔, 滑苔→滑`. Classes 13–19 are TCM organ-region depressions/protrusions
(out of scope for body/coating). **Gap vs spec:** no fine 淡红/淡白/绛 gradation and no explicit 腻苔 — the
grounding engine fills these by rule.

**How it plugs in:** obtain TCM-Tongue → point each `manifest.json` record's `ref` at the matching image id →
`ZhengXiangEngine` selects a pattern-consistent real image for `inspect_tongue` (`source=dataset_selected`).

---

## 2. Pulse (切脉) — no shippable corpus → rule synthesis

Every located *cun-guan-chi* / 28-pulse resource is gated, unlicensed, or request-only:

| Resource | Access | License | Verdict |
|---|---|---|---|
| PolyU Wrist-Pulse datasets (cslzhang) | Open .zip | none-stated (all-rights-reserved) | Reference-only |
| **PulseLM** (PPG-Text) | Gated | Custom research-only | Reference-only |
| Shanghai-UTCM Z-BOX ensemble set | Private | — | Reference-only |
| Six-position MEMS (pregnancy/CHD) | Request | — | Reference-only |
| GB/T 40665.4-2021 切诊操作规范 | Gated (SAMR) | GB/T copyright | Reference-only |

**Consequence & mitigation.** CliniCraft-TCM ships a **rule-based pulse engine** (`clinicraft_tcm/pulse/` +
`zheng_xiang/pulse_rules.py`): the canonical 证→28脉 mapping (public educational knowledge) generates a
寸关尺×左右 reading and an optional synthetic pressure waveform. This is deterministic, replayable, and
license-clean. Institutions with a 脉象仪 corpus can replace the synthesizer behind the same `PulseAPI`.

---

## 3. Cases / EMR / syndrome-differentiation (医案)

| Dataset | Content | Access | License | Verdict |
|---|---|---|---|---|
| **ShenNong-TCM** (`michaelwzhu/ShenNong_TCM_Dataset`) | TCM instruction/QA, herbs/formulas | Open (HF) | **Apache-2.0** | Shippable structure |
| **TCMEval-SDT** (Syndrome-Differentiation-Thought, Sci Data) | SDT reasoning chains | Open (figshare) | **CC-BY-4.0** | Shippable |
| **MTCMB** (Multi-Task TCM Benchmark) | knowledge/reasoning/**safety**/formula | Open (GitHub+Zenodo) | code Apache-2.0, data **CC-BY-4.0** | Shippable — great safety/formula baseline |
| Zhongjing / **CMtMedQA** | multi-turn TCM dialogue | Open (GitHub) | MIT-ish | Reference |
| **TCM-SD** (ZY-BERT) | 大规模辨证 benchmark | Gated (Tianchi) + partial GitHub | **CC-BY-NC-SA-4.0** | Reference-only (NC) |
| **CHD-SEDD** (6,541 CHD 证候要素) | the CHD-SEDD paradigm | Private (CN journal) | Unknown | Reference-only (contact authors) |
| Huatuo-26M / HuatuoGPT | 26M medical QA | Open (partial) | Apache-2.0 | Reference |
| DISC-Med-SFT | med SFT dialogue | Open (HF) | Apache-2.0 | Reference |

**Gap:** no open corpus of **real famous-doctor cases with follow-up trajectories** exists. Mitigation = the
shipped **synthetic case generator** (`pipeline/ingest/synthetic.py`, grounded + paired 同病异治) for
demonstration/CI, and the private 2万 医案 for the real leaderboard.

---

## 4. Terminology & ontologies (辨证受控术语)

| Resource | Access | License | Verdict |
|---|---|---|---|
| **GB/T 16751.2-2021** 证候 (2060 terms) / .1 疾病 / .3 治法 | Gated (SAMR view-only) | GB/T copyright | **Reference-only** — wire via `ControlledVocabulary` |
| **GB/T 15657** 病证分类与代码 | Partly open (NHSA mirror) | GB/T | Reference; codes via NHSA |
| **ICD-11 Ch.26 Traditional Medicine** + ICD-API | Open | **CC BY-ND 3.0 IGO** | Redistributable / API-queryable |
| ZY/T 001 中医病证诊断疗效标准 | Open (older) | SATCM industry std | Reference |
| SymMap / ETCM / TCMBank / TCMID / TCM-KG | Open | mixed (CC-BY … NC-ND) | Reference (KG enrichment) |

**Shipped:** the compact **证候要素 (病位×病性) vocabulary** (`terminology/vocab.py`) — enough for
pattern-element Macro-F1 out of the box; GB/T syndrome-name validation activates when the licensed table is
dropped into `resources/terminology/`.

---

## 5. Formulas (方剂) & herbs (中药)

| Resource | Access | License | Verdict |
|---|---|---|---|
| **TCMSP** | Open | **ODbL** | Reference — pharmacology scale-up |
| **TCMBank** | Open | paper CC-BY-4.0 | Reference |
| **SymMap** | Open | CC-BY-NC-ND-4.0 | Reference (NC) |
| ETCM v2.0 / TCMID / BATMAN-TCM / HERB | Open | academic | Reference |
| 《中华人民共和国药典》2020 (中药) | Paywalled | national std | Reference-only |

**Shipped:** a correct 28-formula composition DB (`resources/formula_db/formula_composition.json`) with
君臣佐使/剂量/炮制 — including the **safety-correct** 龙胆泻肝汤 (川木通, *not* nephrotoxic 关木通). Drives
方证对应 + formula similarity + heuristic prescribing.

---

## 6. Safety rules (配伍禁忌 / 妊娠 / 毒性 / 病证结合) — fully shipped

The rule **content** is classical / pharmacopoeia-sourced public knowledge and is encoded in full
(`clinicraft_tcm/verifier/safety_data.py`, exported to `resources/jinji_rules/`): 十八反, 十九畏,
妊娠禁用/慎用, 有毒中药 processing/dose limits, 马兜铃酸 nephrotoxic list, 特殊煎法, 中西药相互作用, and a
西医急症红旗 referral table. These require no external dataset.

---

## 7. Harnesses & embodied clinical baselines

| Resource | License | Use |
|---|---|---|
| **Inspect** (UK AISI), **lm-evaluation-harness** | MIT | eval-harness patterns |
| **AgentClinic**, **AI-Hospital/MVME**, **MedAgentBench** | MIT | interactive-clinical design references |
| **GameCraft-Bench** | Apache-2.0 | execution-grounded / replay / hidden-rubric lineage |
| SDBench/MAI-DxO, AMIE | not released / proprietary | design inspiration only |
| MedCaseReasoning | MIT | case-reasoning reference |

CliniCraft-TCM ships its **own** typed environment + verifier + judge (this repo) rather than depending on
one harness, but mirrors their oracle/nop anchors, seeded replay, hidden rubric, and multimodal judge.

---

## 8. Provenance

Sourcing was produced by an 8-category parallel web survey with a per-resource adversarial
access/license verification pass (28 agents). Where a verdict is "UNKNOWN", the resource is treated as
**reference-only** until its license is confirmed — the harness never ships data it cannot license.
