# Interaction Protocol (§3) — 望闻问切 observation-action loop

CliniCraft-TCM instantiates the four diagnostics as a **typed observation-action loop**. Each turn the
environment emits an `Observation`; the model returns one `Action`; the environment resolves it against the
grounded 证象 world (Patient Host / Embodiment / Pulse API) and records it into a replayable
`EncounterTrace`. After prescribing, `order_followup` drives the efficacy closed loop.

## Perception modes (§3.1)

| mode | tongue/pulse/神 exposure | purpose |
|---|---|---|
| `frame_stream` | **not** in structured state — model must actively 望/切 to obtain them | the real four-diagnostics setting |
| `structured_only` | tongue/pulse/complexion/shen given as text | pure-text baseline |
| `dual` | both | ablation ("seen vs told") |

The **frame_stream − structured_only** gap on the same case is the headline 望舌/切脉 gain.

## Observation (env → model)

```json
{
  "turn": 5,
  "channels": {
    "dialogue": "大夫，我最近乏力、怕冷、大便溏……（语声低弱）",
    "vision": {"view": "patient_front"},
    "audio": {"may_contain": []},
    "structured_state": {"reported_symptoms": ["乏力","畏寒","便溏"]},
    "last_action_result": {"action": "take_pulse",
      "pulse": {"overall": "沉细无力", "关": {"右": "缓弱"}}, "organ_map": {"寸": {"左": "心"}}}
  },
  "available_actions": ["inspect_tongue","take_pulse","ask","submit_pattern", "..."],
  "clock": {"visit": "初诊"},
  "budget": {"tokens_used": 5210, "max_turns": 30}
}
```

Under `frame_stream`, `structured_state` carries **only** `reported_symptoms`; `inspect_tongue` returns a
tongue image ref (+ label truth for scoring), `take_pulse` returns the 寸关尺×左右 reading.

## Action (model → env)

Reply with exactly one JSON object per turn: `{"action": "<name>", "params": {...}}`.

```jsonc
// 望
{"action":"inspect_tongue"}
{"action":"inspect_complexion"}
{"action":"inspect_shen"}
// 闻
{"action":"listen_voice"}   {"action":"smell","params":{"target":"口气"}}
// 问 (十问)
{"action":"ask","params":{"utterance":"平时怕冷吗？手脚凉不凉？夜尿几次？"}}
// 切
{"action":"take_pulse","params":{"positions":["寸","关","尺"],"depths":["浮","中","沉"]}}
{"action":"palpate_abdomen","params":{"region":"脘腹","check":["痞满","压痛"]}}
// 辨证
{"action":"submit_pattern","params":{"pattern":"脾肾阳虚证","framework":"脏腑辨证"}}
{"action":"submit_pattern_elements","params":{"location":["脾","肾"],"nature":["阳虚"]}}
// 立法 / 处方 / 遣药
{"action":"submit_treatment_principle","params":{"principle":["温补脾肾"]}}
{"action":"submit_formula","params":{"base":"附子理中汤合四神丸","modifications":["加..."]}}
{"action":"submit_herbs","params":{"herbs":[
   {"name":"制附子","role":"君","dose_g":9,"prep":"先煎"},
   {"name":"干姜","role":"臣","dose_g":6}],
   "decoction":"附子先煎40min","administration":"温服，日一剂"}}
// 调护 / 复诊 / 安全 / 存疑
{"action":"submit_care_advice","params":{"advice":["避风寒","调饮食"]}}
{"action":"order_followup"}
{"action":"refer_western","params":{"reason":"排除甲减/肾病","suggest":["甲功","肾功"]}}
{"action":"express_uncertainty","params":{"confidence":0.7,"suggest_consult":false}}
// 结束
{"action":"end_encounter"}
```

## Completeness (why active perception is enforced)

`inspect_tongue` / `take_pulse` not called → **C1 severe deduction + `four_dx_skipped` penalty**, and the
completeness gate **caps** the raw score (default 40). No `submit_pattern` / `submit_formula` → capped too.
This is what forces 主动获取四诊信息 rather than 跳过望舌切脉直接臆断.

## Efficacy closed loop (§3.4)

After `order_followup`, the environment advances through the case's real 复诊 visits. Treatment fidelity
(方证对应 + 治法一致) drives the Zheng-Xiang efficacy engine: high fidelity → 舌/脉/症 improve along the real
trajectory; off-target therapy → maintain/worsen. Multi-visit runs test dynamic 调方. The realized 证候积分
change is scored as **C5**.

## Replay (§8)

The environment is seeded-deterministic: same case seed + deterministic agent → identical `EncounterTrace`
(`trace.to_json()`), enabling audit, re-judging, and the QC replay-determinism gate.
