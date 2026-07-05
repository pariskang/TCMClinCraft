"""CliniCraft-TCM v4.0 (岐黄拟境)

An execution-grounded, embodied, active four-diagnostics (望闻问切) syndrome-
differentiation & treatment (辨证论治) evaluation benchmark for Traditional
Chinese Medicine models.

Top-level API::

    from clinicraft_tcm import load_case, run_case
    from clinicraft_tcm.agents import OracleAgent, NopAgent, HeuristicAgent

    case, presentation, rubric = load_case("cases/泄泻/TCM-SPLEEN-00761")
    result = run_case(case, presentation, rubric, OracleAgent())
    print(result.scorecard.final)
"""

from clinicraft_tcm.caseio import load_case, load_rubric, save_case
from clinicraft_tcm.runner import EvalResult, evaluate_suite, run_case

__version__ = "4.0.0"

__all__ = [
    "__version__",
    "load_case", "load_rubric", "save_case",
    "run_case", "evaluate_suite", "EvalResult",
]
