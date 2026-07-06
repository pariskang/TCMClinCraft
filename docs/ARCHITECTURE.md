# Architecture

CliniCraft-TCM is a six-layer stack (L0–L6). Each layer is a Python subpackage with a narrow contract.

## L0 — Case-script substrate (`pipeline/` → `cases/`)

Real / synthetic 医案 become playable case scripts through a 7-stage pipeline (§6):

```
ingest → bianzheng_annotate → consensus → zx_ground → embody → package → qc
```

* **ingest** (`pipeline/ingest/`) — `extract_structured` maps a record onto `TCMCase`; `extract_freetext`
  is a pluggable LLM extractor; `synthetic.py` generates contamination-free demo cases (incl. paired
  同病异治 sets and an emergency case).
* **bianzheng_annotate** — normalizes 证候要素 onto the controlled vocabulary, flags OOV for human review.
* **consensus** — aggregates ≥3 experts' Delphi annotations into a `GoldStandard` + agreement statistic.
* **zx_ground** — applies the Zheng-Xiang engine (fill + validate 象-证 consistency).
* **embody** — attaches avatar / tongue-asset / voice descriptors (with AIGC labels).
* **package** — writes `presentation.md` + `world_config.yaml` + `gtg_tcm.json` + `tests/rubric.json`.
* **qc** — schema / terminology / 象-证 / replay-determinism / oracle-high · nop-zero gates.

## L1 — Zheng-Xiang grounding engine (`clinicraft_tcm/zheng_xiang/`)

The TCM analogue of a physiology engine. Ground truth is the **证候**; the four-diagnostics 象 are its
expression. `ZhengXiangEngine.ground()` generates a self-consistent 舌/脉/面色/神/症 from the pattern
elements (rules in `terminology/mappings.py`), tagging provenance
(`real_case | dataset_selected | rule_generated`). `check_consistency()` validates 脉症/舌症合参.
`efficacy.py` is the 复诊 证候积分 transition model.

## L2 — Patient Host (`clinicraft_tcm/patient/`)

Role-plays the patient during 问诊. **Hallucination guard**: every answer traces to a grounded fact
(authored `inquiry` → nature-rule defaults → truthful negative); never invents a positive finding.
`persona`/`disclosure` shape tone & how readily symptoms surface (so the SUT must probe). Carries
follow-up memory across visits.

## L3 — Embodiment / rendering & sensing (`clinicraft_tcm/render/`, `clinicraft_tcm/pulse/`)

Headless: maps 证象 → avatar params / tongue-image ref / voice tags, and the `PulseAPI` returns
寸关尺×左右 readings (+ optional synthetic waveform). Godot/Unity/UE5+MetaHuman back-ends (Tier A/B)
consume the same descriptors. Every generated asset carries an **AIGC label** (`render/aigc.py`).

## L4 — Interaction environment (`clinicraft_tcm/environment/`)

`TCMClinicalEnvironment` runs the typed observation-action loop, dispatches actions to L1–L3, records the
`EncounterTrace`, and runs the 复诊 efficacy loop. Seeded-deterministic for replay.

## L5 — Evaluation (`clinicraft_tcm/verifier/`, `judge/`, `dashboard/`)

* **verifier** — automatic scorers: 证候要素 F1, 方证对应, safety board (hard veto), completeness gate, and
  the composite `score_encounter` implementing the §7 formula.
* **judge** — `MockJudge` (LLM-free deterministic proxy, keeps CI/validity) and `LLMJudge` (multimodal,
  hidden-rubric, anchored to consensus gold; report κ). `evaluate_rubric` rolls up per-requirement results.
* **dashboard** — leaderboard, six-dimension means, **frame-vs-structured gain**, safety board, ECE,
  stratified breakdowns, and **同病异治 (SBDT)** paired analysis.

## L6 — Governance (`governance/`)

De-identification (GB/T 42460), classification (GB/T 39725), ethics, 名医经验 consent, AIGC labelling. No
patient data in-repo; the 2万 医案 live on an in-house leaderboard.

## Data model (`clinicraft_tcm/schemas.py`)

All objects are `dataclasses` serialized via `serde.py` (no pydantic dependency). Core types: `TCMCase`,
`WorldConfig`/`ZhengXiang`/`PatternElements`, `GoldStandard`/`HerbSpec`, `Observation`/`Action`,
`Rubric`. Agents implement the `Agent` interface (`act(observation) -> Action`).

## Anchors (§8)

* **oracle** — replays the consensus gold → upper bound (must score high).
* **nop** — empty agent → lower bound (must score ≈ 0).
* **heuristic / text_only** — rule-based baselines demonstrating discrimination and the perception gain.
