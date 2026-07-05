"""Reference & adapter agents (the SUT interface)."""

from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.agents.heuristic import HeuristicAgent
from clinicraft_tcm.agents.llm import LLMAgent, build_anthropic_chat_fn
from clinicraft_tcm.agents.nop import NopAgent
from clinicraft_tcm.agents.oracle import OracleAgent
from clinicraft_tcm.agents.text_only import TextOnlyAgent

__all__ = [
    "Agent", "OracleAgent", "NopAgent", "HeuristicAgent", "TextOnlyAgent", "LLMAgent",
    "build_anthropic_chat_fn", "make_agent",
]

_BUILTIN = {"oracle": OracleAgent, "nop": NopAgent, "heuristic": HeuristicAgent,
            "text_only": TextOnlyAgent}


def make_agent(name: str, **kwargs) -> Agent:
    """Instantiate a built-in agent by name (oracle/nop/heuristic)."""
    key = name.lower()
    if key in _BUILTIN:
        return _BUILTIN[key]()
    raise ValueError(f"unknown built-in agent: {name!r}. "
                     f"For an LLM, construct LLMAgent(chat_fn=...) directly.")
