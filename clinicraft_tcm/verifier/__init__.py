"""Automatic verifiers for the six evaluation dimensions (§7)."""

from clinicraft_tcm.verifier.score import JudgeSignals, Scorecard, score_encounter

__all__ = ["score_encounter", "Scorecard", "JudgeSignals"]
