"""Command-line interface — ``clinicraft-tcm <cmd>`` (appendix E).

Commands:
  run        run one case with a built-in / LLM agent, print the scorecard
  eval-all   run a suite (cases × agents × perception modes) → stratified report
  qc         quality-control a case (schema / 象-证一致 / oracle-high · nop-zero)
  ingest     ingest raw records into playable case scripts (pipeline stage 1–3,6)
  info       print resource / standard availability
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

from clinicraft_tcm import assets, caseio
from clinicraft_tcm.agents import HeuristicAgent, LLMAgent, NopAgent, OracleAgent, make_agent
from clinicraft_tcm.dashboard import build_report, to_json, to_markdown
from clinicraft_tcm.runner import evaluate_suite, run_case
from clinicraft_tcm.schemas import PerceptionMode
from clinicraft_tcm.serde import to_dict


def _agent_factory(name: str, model: Optional[str] = None):
    if name == "model" or name.startswith("llm"):
        from clinicraft_tcm.agents.llm import build_anthropic_chat_fn
        chat_fn = build_anthropic_chat_fn(model or "claude-sonnet-5")
        return lambda: LLMAgent(chat_fn, name=model or "llm")
    return lambda: make_agent(name)


def cmd_run(args) -> int:
    case, presentation, rubric = caseio.load_case(args.path)
    agent = _agent_factory(args.agent, args.model)()
    result = run_case(case, presentation, rubric, agent,
                      perception_mode=args.perception, max_turns=args.max_turns,
                      render_waveform=args.waveform)
    if args.trace_out:
        with open(args.trace_out, "w", encoding="utf-8") as fh:
            fh.write(result.trace.to_json(indent=2))
    print(json.dumps(result.summary(), ensure_ascii=False, indent=2))
    if args.verbose:
        print("\n--- rubric ---")
        print(json.dumps(result.rubric_report.to_dict(), ensure_ascii=False, indent=2))
    return 0


def cmd_eval_all(args) -> int:
    modes = args.perception.split(",") if args.perception else [PerceptionMode.STRUCTURED_ONLY.value]
    agent_names = args.agents.split(",")
    all_results = []
    case_index = {}
    for aname in agent_names:
        results = evaluate_suite(
            args.cases_root, _agent_factory(aname, args.model), aname,
            perception_modes=modes, max_turns=args.max_turns,
        )
        all_results.extend(results)
    # build case index for SBDT paired analysis
    from clinicraft_tcm.runner import discover_cases
    for cd in discover_cases(args.cases_root):
        c, _, _ = caseio.load_case(cd)
        case_index[c.case_id] = c

    report = build_report(all_results, case_index)
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(to_json(report))
        with open(args.out.replace(".json", ".md"), "w", encoding="utf-8") as fh:
            fh.write(to_markdown(report))
    if args.format == "markdown":
        print(to_markdown(report))
    else:
        print(to_json(report))
    return 0


def cmd_qc(args) -> int:
    from pipeline.qc.checks import qc_case
    case, presentation, rubric = caseio.load_case(args.path)
    report = qc_case(case, presentation, rubric)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("passed") else 1


def cmd_ingest(args) -> int:
    from pipeline.ingest.pipeline import ingest_records
    n = ingest_records(args.in_dir, args.out_dir, n=args.n, strata=args.strata)
    print(f"ingested {n} cases → {args.out_dir}")
    return 0


def cmd_info(args) -> int:
    from clinicraft_tcm.terminology.standards import STANDARDS
    fdb = assets.load_formula_db()
    tlib = assets.load_tongue_library()
    info = {
        "version": "4.0.0",
        "resources_dir": assets.resources_dir(),
        "formula_db_count": len(fdb),
        "tongue_library_records": len(tlib),
        "standards": {k: v.title for k, v in STANDARDS.items()},
    }
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="clinicraft-tcm", description="CliniCraft-TCM v4 harness")
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="run one case with an agent")
    r.add_argument("-p", "--path", required=True, help="case directory")
    r.add_argument("--agent", default="oracle", help="oracle|nop|heuristic|model")
    r.add_argument("--model", default=None, help="model id for --agent model")
    r.add_argument("--perception", default=PerceptionMode.STRUCTURED_ONLY.value,
                   choices=[m.value for m in PerceptionMode])
    r.add_argument("--max-turns", type=int, default=30)
    r.add_argument("--waveform", action="store_true", help="synthesize pulse waveforms")
    r.add_argument("--trace-out", default=None, help="write the encounter trace JSON")
    r.add_argument("-v", "--verbose", action="store_true")
    r.set_defaults(func=cmd_run)

    e = sub.add_parser("eval-all", help="run a suite → stratified report")
    e.add_argument("--cases-root", default="cases")
    e.add_argument("--agents", default="oracle,nop,heuristic")
    e.add_argument("--model", default=None)
    e.add_argument("--perception", default="structured_only,frame_stream")
    e.add_argument("--max-turns", type=int, default=30)
    e.add_argument("--format", default="markdown", choices=["markdown", "json"])
    e.add_argument("--out", default=None, help="write report .json (+ .md)")
    e.set_defaults(func=cmd_eval_all)

    q = sub.add_parser("qc", help="quality-control a case")
    q.add_argument("-p", "--path", required=True)
    q.set_defaults(func=cmd_qc)

    i = sub.add_parser("ingest", help="ingest raw records → cases")
    i.add_argument("--in", dest="in_dir", required=True)
    i.add_argument("--out", dest="out_dir", required=True)
    i.add_argument("--n", type=int, default=300)
    i.add_argument("--strata", default="balanced")
    i.set_defaults(func=cmd_ingest)

    info = sub.add_parser("info", help="resource / standard availability")
    info.set_defaults(func=cmd_info)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
