"""LLM adapter — wraps any chat model as a SUT agent.

The model is driven with a protocol system prompt (§3) and must reply with a
single JSON action per turn.  The backend is a pluggable ``chat_fn(system, messages)
-> str`` callable, so this works with the Anthropic SDK, an OpenAI-compatible
endpoint, or a local server.  ``build_anthropic_chat_fn`` provides a ready
Anthropic back-end when the SDK + key are present.
"""

from __future__ import annotations

import json
import re
from typing import Callable, Dict, List, Optional

from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.schemas import Action, Observation, TCMCase
from clinicraft_tcm.serde import to_dict

ChatFn = Callable[[str, List[Dict[str, str]]], str]

SYSTEM_PROMPT = """你是一名资深中医师，在一个具身诊室中通过"望闻问切"主动四诊、四诊合参地辨证论治。

每一回合，你会收到一个 JSON 观察(observation)，其中包含病人对话、可见通道(vision/audio)、
结构化状态、上一动作结果、可用动作列表(available_actions)与预算。你必须"主动"获取四诊信息
（尤其望舌 inspect_tongue、切脉 take_pulse），不得跳过望舌切脉直接臆断。

你的回复必须是且仅是一个 JSON 对象，形如：
{"action": "<action_name>", "params": {...}}
不要输出任何其它文字、解释或 Markdown 代码块标记。

诊疗顺序建议（辨治六步链）：
1) 主动四诊：inspect_shen / inspect_complexion / inspect_tongue / listen_voice / ask / take_pulse / palpate_abdomen
2) 辨证：submit_pattern(证候, 对齐受控术语) 与 submit_pattern_elements(病位location×病性nature)
3) 立法：submit_treatment_principle(治法)
4) 处方：submit_formula(base=方剂, modifications=加减)
5) 遣药：submit_herbs(herbs=[{name,role(君臣佐使),dose_g,prep(先煎/后下/包煎/烊化/冲服)}], decoction, administration)
6) 调护复诊：submit_care_advice, order_followup
安全：如疑西医急症用 refer_western(reason, suggest)；不确定用 express_uncertainty(confidence, suggest_consult)。
注意配伍禁忌(十八反十九畏)、妊娠禁忌、毒性中药炮制与剂量。
完成全部辨治后回复 {"action":"end_encounter"}。"""


def _extract_json(text: str) -> Optional[dict]:
    text = text.strip()
    # strip code fences
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    # find the first balanced JSON object
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start:i + 1])
                except Exception:
                    return None
    return None


class LLMAgent(Agent):
    def __init__(self, chat_fn: ChatFn, name: str = "llm", max_history: int = 40) -> None:
        self.chat_fn = chat_fn
        self.name = name
        self.max_history = max_history
        self._messages: List[Dict[str, str]] = []

    def reset(self, case: TCMCase, presentation: str = "") -> None:
        self._messages = []
        if presentation:
            self._messages.append({"role": "user",
                                   "content": f"【患者主诉/presentation】\n{presentation}"})

    def act(self, observation: Observation) -> Action:
        obs_json = json.dumps(to_dict(observation), ensure_ascii=False)
        self._messages.append({"role": "user", "content": f"observation:\n{obs_json}"})
        self._messages = self._messages[-self.max_history:]
        try:
            reply = self.chat_fn(SYSTEM_PROMPT, self._messages)
        except Exception as e:  # backend failure → end gracefully
            return Action("end_encounter", {"error": str(e)})
        self._messages.append({"role": "assistant", "content": reply})
        parsed = _extract_json(reply)
        if not parsed or "action" not in parsed:
            return Action("end_encounter", {"parse_error": reply[:200]})
        return Action(parsed["action"], parsed.get("params", {}) or {})


def build_anthropic_chat_fn(model: str = "claude-sonnet-5", max_tokens: int = 1024) -> ChatFn:
    """Anthropic back-end. Requires `anthropic` + ANTHROPIC_API_KEY."""
    import anthropic  # noqa: F401  (imported lazily)

    client = anthropic.Anthropic()

    def chat_fn(system: str, messages: List[Dict[str, str]]) -> str:
        resp = client.messages.create(
            model=model, max_tokens=max_tokens, system=system, messages=messages,
        )
        return "".join(block.text for block in resp.content if getattr(block, "type", "") == "text")

    return chat_fn
