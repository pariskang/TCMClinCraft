"""Agent interface — the System-Under-Test (SUT) contract.

An agent observes typed :class:`Observation`s and emits typed :class:`Action`s.
The benchmark ships reference agents (oracle / nop) and an LLM adapter; any TCM
model is evaluated by wrapping it in this interface.
"""

from __future__ import annotations

import abc
from typing import Optional

from clinicraft_tcm.schemas import Action, Observation, TCMCase


class Agent(abc.ABC):
    name: str = "agent"

    def reset(self, case: TCMCase, presentation: str = "") -> None:
        """Called once at the start of an encounter with the visible presentation."""

    @abc.abstractmethod
    def act(self, observation: Observation) -> Action:
        """Return the next action given the current observation."""

    def observe_reward(self, info: dict) -> None:  # optional hook
        """Called with post-action info (e.g. follow-up outcome)."""
