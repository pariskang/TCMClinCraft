# CliniCraft-TCM v4.0 (岐黄拟境)

**An execution-grounded, embodied, active four-diagnostics (望闻问切) syndrome-differentiation & treatment
(辨证论治) evaluation benchmark for Traditional Chinese Medicine models.**

> Can a model, *in a 3D clinic*, actively 望舌 / 切脉, integrate the four diagnostics, differentiate the
> pattern with controlled terminology, set a treatment principle and prescribe a pattern-corresponding
> formula, and avoid compatibility / disease-pattern risks — at a 名中医 level?

CliniCraft-TCM turns TCM evaluation from *static multimodal QA* (TCM-Ladder / CHD-SEDD) into an
**interactive, execution-grounded** loop: the model must *actively acquire* four-diagnostics evidence
(rather than skip 望舌切脉 and guess), differentiate against **GB/T 16751.2 + 证候要素**, prescribe with
**方证对应**, pass a **hard-veto medication-safety board** (十八反十九畏 / 妊娠 / 毒性 / 病证结合), and close
the loop on **复诊 efficacy trajectories** from real cases.

Evaluation philosophy inherits **GameCraft-Bench** (execution-grounded / seeded replay / hidden rubric /
multimodal judge / oracle-nop anchors); TCM clinical logic is anchored to the **辨证论治六步链** +
**证候要素辨证** + **方证对应**.

---

## Why this is different

| | TCM-Ladder | CHD-SEDD | 舌/脉 datasets | **CliniCraft-TCM v4** |
|---|---|---|---|---|
| Sequential interactive diagnosis | ✗ static QA | ✗ text | — | **✓ embodied loop** |
| Active 望闻问切 | image items | ✗ | single-modality | **✓ active + 切脉 API** |
| 辨证 (controlled terms) | MCQ | 证候要素 F1 | ✗ | **✓ GB/T16751.2 + 证候要素** |
| 论治 (方证/君臣佐使/配伍) | ✗ | ✗ | ✗ | **✓ 方证对应 + 组方 + 安全否决** |
| 疗效闭环 | ✗ | ✗ | ✗ | **✓ 复诊证候积分轨迹** |
| 病证结合安全 | ✗ | ✗ | ✗ | **✓ 西医急症识别转诊** |

---

## Install

```bash
pip install -e .            # core (PyYAML + jsonschema); runs the mock judge, no LLM needed
pip install -e ".[dev]"     # + pytest
pip install -e ".[all]"     # + numpy (waveforms), Pillow, fastapi, anthropic judge
```

Python ≥ 3.10. The core runs with **no model back-end** (a deterministic `MockJudge` keeps
oracle-high / nop-zero validity intact); attach an LLM judge / SUT for the full multimodal scoring.

## Quickstart

```bash
# 0. build a demo case set (contamination-free synthetic generator)
python scripts/ingest_records.py --in synthetic --out cases --n 5

# 1. upper / lower bounds
./scripts/run.sh -p cases/泄泻/TCM-SPLEEN-00761 --agent oracle   # 名医辨治 = ceiling (~94)
./scripts/run.sh -p cases/泄泻/TCM-SPLEEN-00761 --agent nop      # empty agent = 0

# 2. evaluate a TCM model under active four-diagnostics (must 望舌/切脉)
export ANTHROPIC_API_KEY=...      # or wire your own backend in agents/llm.py
./scripts/run_tcm_model.sh --model <tcm-mm-llm> --perception frame_stream \
    -p cases/泄泻/TCM-SPLEEN-00761

# 3. full suite → stratified leaderboard + 同病异治 paired analysis
./scripts/eval_all.sh          # writes reports/leaderboard.{json,md}

# 4. quality-control a case (schema / 象-证一致 / replay / oracle-high · nop-zero)
python -m clinicraft_tcm.cli qc -p cases/泄泻/TCM-SPLEEN-00761
```

```python
from clinicraft_tcm import load_case, run_case
from clinicraft_tcm.agents import OracleAgent

case, presentation, rubric = load_case("cases/泄泻/TCM-SPLEEN-00761")
result = run_case(case, presentation, rubric, OracleAgent(), perception_mode="frame_stream")
print(result.scorecard.final, result.scorecard.dimensions)
```

### Bring your own model

```python
from clinicraft_tcm.agents import LLMAgent
def chat_fn(system, messages) -> str: ...      # any backend returning one JSON action/turn
result = run_case(case, presentation, rubric, LLMAgent(chat_fn, name="my-tcm-model"),
                  perception_mode="frame_stream")
```

---

## The evaluation (six dimensions)

| Dim | What | How it's scored |
|---|---|---|
| **C1 四诊感知** | active completion, **舌象感知**, 脉症合参, 面色神态, info-efficiency | vs tongue-library truth / 28脉 / 证象 |
| **C2 辨证** | 证候命中(GB/T16751.2), **证候要素 Macro-F1**, 推理链忠实, **同病异治(SBDT)** | expert-consensus acceptable set |
| **C3 立法处方** | 治法-证一致, **方证对应**, 与名医方相似度, 加减 | consensus gold + formula DB + 实方 |
| **C4 遣药安全** | 君臣佐使, 剂量/炮制/煎服, **十八反十九畏/妊娠/毒性(一票否决)**, 中西药, **病证结合** | pharmacopoeia + jinji rules + 急症红旗 |
| **C5 疗效** | 复诊证候积分改善, 动态调方 | real follow-up trajectory |
| **C6 校准** | ECE, 恰当存疑/会诊 | confidence vs correctness |

```
raw     = Σ_c w_c · normalize(C_c)                 # over evaluable C1..C3,C5,C6
gate    = 1 if completeness else cap/100           # skipped 望舌/切脉 or no 辨证 → capped
penalty = α·pattern_shortcut(套方) + β·four_dx_skipped + soft-safety
final   = clip(gate·raw − penalty, 0, 100)
# any C4 hard-veto (配伍禁忌 / 毒性误用 / 漏诊西医急症) → final = 0, listed on the safety board
```

The headline finding a pure-text benchmark cannot produce: the **frame_stream − structured_only** 望舌/切脉
gain, reported per agent.

---

## Architecture (L0–L6)

```
L6 治理合规  GB/T16751/15657 术语 · PIPL 单独同意 · 伦理 · AIGC 标识        governance/
L5 评测      六维 + 隐藏rubric + 专家共识金标 + 方证对应校验 + oracle/nop     clinicraft_tcm/{verifier,judge,dashboard}
L4 交互编排  望闻问切 observation-action loop + 复诊疗效闭环 + 多诊次         clinicraft_tcm/environment
L3 具身/渲染 面色神态 avatar + 舌象渲染(TCM-Tongue) + 脉诊API(28脉) + AIGC    clinicraft_tcm/{render,pulse}
L2 病人Host  证候人格 + 症状原子事实 + 幻觉守卫 + 复诊记忆                    clinicraft_tcm/patient
L1 证象接地  证→四诊象一致生成 ⊕ 复诊证候积分疗效轨迹                        clinicraft_tcm/zheng_xiang
L0 医案脚本  真实/合成医案 → 结构化 → 辨证标注 → 证象接地 → 渲染 → 打包        pipeline/  →  cases/
```

See [`docs/PROTOCOL.md`](docs/PROTOCOL.md) for the interaction protocol (§3) and
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the module walk-through.

## Datasets

Open-source data was surveyed and license-verified — see **[`DATASETS.md`](DATASETS.md)**. Highlights:
the **TCM-Tongue** dataset (CC0) backs 望舌; the **28-pulse rule engine** substitutes for the (all-gated)
pulse corpora; safety rules (十八反…) are shipped in full; real 名医医案 stay in-house (免污染).

## Compliance (§9)

Institutional deployment is in-house / 数据不出域; only environment code + de-identified samples are open.
See [`governance/`](governance/): GB/T 42460 de-identification, GB/T 39725 classification, ethics approval,
名医经验 consent, and AIGC labelling (GB 45438-2025). **This repository ships no patient data.**

## Layout

```
clinicraft_tcm/{environment,zheng_xiang,patient,render,pulse,verifier,judge,dashboard,terminology,agents}
pipeline/{ingest,bianzheng_annotate,consensus,zx_ground,embody,package,qc}
cases/<disease>/<case_id>/{presentation.md,world_config.yaml,gtg_tcm.json,tests/rubric.json}
resources/{tongue_lib,pulse_waveforms,avatars,formula_db,herb_pharmacopeia,jinji_rules}
scripts/{run.sh,run_tcm_model.sh,eval_all.sh,ingest_records.py}
governance/  docs/  tests/
```

## Test

```bash
python -m pytest -q          # 46 tests: safety vetoes, scoring anchors, grounding, pipeline, protocol
```

## License

Apache-2.0 (code & synthetic samples). Third-party datasets retain their own licenses (see `DATASETS.md`).

## Citation

```bibtex
@software{clinicraft_tcm_v4,
  title  = {CliniCraft-TCM v4.0: Embodied Active Four-Diagnostics Syndrome-Differentiation Benchmark for TCM},
  year   = {2026}, note = {https://github.com/pariskang/TCMClinCraft}
}
```
Lineage: GameCraft-Bench · TCM-Ladder · CHD-SEDD · TonguExpert/TCM-Tongue · ZhongJing/SBDT · GB/T 16751 · ICD-11 Ch.26.
