"""No-op agent (§8) — the lower-bound anchor. Does nothing → score ≈ 0.

Also an ``oracle-nop`` validity probe (§10): a benchmark whose nop scores well is
leaking answers.
"""

from __future__ import annotations

from clinicraft_tcm.agents.base import Agent
from clinicraft_tcm.schemas import Action, Observation


class NopAgent(Agent):
    name = "nop"

    def act(self, observation: Observation) -> Action:
        return Action("end_encounter")
