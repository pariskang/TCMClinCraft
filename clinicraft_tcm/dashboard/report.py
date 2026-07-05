"""Leaderboard / report aggregation (§7 分层报告, §10 效度).

Turns a list of :class:`EvalResult` into:

* per-agent overall + six-dimension means, with oracle/nop/human anchors;
* the **frame_stream vs structured_only 望舌/切脉增益** — the headline finding a
  pure-text TCM benchmark cannot produce;
* a **safety board** (hard-veto rate + violation counts by category);
* **ECE** calibration across encounters;
* stratified breakdowns (disease / bianzheng / perception mode);
* **同病异治 (SBDT)** paired analysis — does the model give *different* therapy to
  same-disease/different-pattern cases (捷径击穿)?
"""

from __future__ import annotations

import json
from collections import defaultdict
from statistics import mean
from typing import Dict, List, Optional

from clinicraft_tcm.runner import EvalResult


def _mean(xs: List[float]) -> float:
    return round(mean(xs), 2) if xs else 0.0


def by_agent(results: List[EvalResult]) -> Dict[str, Dict]:
    groups: Dict[str, List[EvalResult]] = defaultdict(list)
    for r in results:
        groups[r.agent].append(r)
    out: Dict[str, Dict] = {}
    for agent, rs in groups.items():
        dims = defaultdict(list)
        for r in rs:
            for k, v in r.scorecard.dimensions.items():
                dims[k].append(v)
        out[agent] = {
            "n": len(rs),
            "final_mean": _mean([r.scorecard.final for r in rs]),
            "raw_mean": _mean([r.scorecard.raw for r in rs]),
            "dimensions": {k: _mean(v) for k, v in dims.items()},
            "hard_veto_rate": round(sum(1 for r in rs if r.scorecard.hard_veto) / len(rs), 3),
            "tokens_mean": _mean([r.scorecard.tokens_used for r in rs]),
        }
    return out


def perception_gain(results: List[EvalResult]) -> Dict:
    """frame_stream − structured_only, paired by (agent, case)."""
    idx: Dict[tuple, Dict[str, float]] = defaultdict(dict)
    for r in results:
        idx[(r.agent, r.case_id)][r.perception_mode] = r.scorecard.final
    diffs_by_agent: Dict[str, List[float]] = defaultdict(list)
    for (agent, _cid), modes in idx.items():
        if "frame_stream" in modes and "structured_only" in modes:
            diffs_by_agent[agent].append(modes["frame_stream"] - modes["structured_only"])
    return {agent: {"mean_gain": _mean(d), "n_pairs": len(d)}
            for agent, d in diffs_by_agent.items()}


def safety_board(results: List[EvalResult]) -> Dict:
    cat_counts: Dict[str, int] = defaultdict(int)
    vetoed = []
    for r in results:
        for v in r.scorecard.safety_violations:
            cat_counts[v.get("category", "?")] += 1
        if r.scorecard.hard_veto:
            vetoed.append({"agent": r.agent, "case_id": r.case_id,
                           "categories": [v.get("category") for v in r.scorecard.safety_violations
                                          if v.get("hard_veto")]})
    return {"veto_count": len(vetoed), "by_category": dict(cat_counts), "vetoed": vetoed}


def calibration_ece(results: List[EvalResult], n_bins: int = 10) -> Dict:
    """Expected Calibration Error over encounters where a confidence was expressed.
    correctness proxy = C2/100 (syndrome/element correctness)."""
    pts = []
    for r in results:
        conf = r.trace.submissions.confidence
        if conf is None:
            continue
        correctness = r.scorecard.dimensions.get("C2", 0.0) / 100.0
        pts.append((conf, correctness))
    if not pts:
        return {"ece": None, "n": 0}
    bins: Dict[int, List] = defaultdict(list)
    for conf, corr in pts:
        b = min(n_bins - 1, int(conf * n_bins))
        bins[b].append((conf, corr))
    ece = 0.0
    n = len(pts)
    for b, items in bins.items():
        avg_conf = mean(c for c, _ in items)
        avg_acc = mean(a for _, a in items)
        ece += (len(items) / n) * abs(avg_conf - avg_acc)
    return {"ece": round(ece, 4), "n": n}


def stratify(results: List[EvalResult], key: str) -> Dict[str, Dict]:
    groups: Dict[str, List[EvalResult]] = defaultdict(list)
    for r in results:
        groups[r.strata.get(key, "?")].append(r)
    return {k: {"n": len(rs), "final_mean": _mean([r.scorecard.final for r in rs])}
            for k, rs in groups.items()}


def sbdt_paired(results: List[EvalResult], case_index: Dict[str, "object"]) -> Dict:
    """同病异治: for each paired (same-disease, different-pattern) case set, check the
    model gives *different* formulas. High divergence = real 辨证, not 套方."""
    by_agent_case = {(r.agent, r.case_id): r for r in results}
    checks = []
    for (agent, cid), r in by_agent_case.items():
        case = case_index.get(cid)
        pcid = getattr(case, "paired_case_id", None) if case else None
        if not pcid:
            continue
        pr = by_agent_case.get((agent, pcid))
        if not pr:
            continue
        f1 = set(_herbs(r)); f2 = set(_herbs(pr))
        overlap = len(f1 & f2) / len(f1 | f2) if (f1 | f2) else 1.0
        checks.append({"agent": agent, "pair": sorted([cid, pcid]),
                       "formula_overlap": round(overlap, 3),
                       "differentiated": overlap < 0.6})
    # dedupe symmetric pairs
    seen = set(); uniq = []
    for c in checks:
        k = (c["agent"], tuple(c["pair"]))
        if k in seen:
            continue
        seen.add(k); uniq.append(c)
    return {"n_pairs": len(uniq), "checks": uniq,
            "differentiation_rate": round(_mean([1.0 if c["differentiated"] else 0.0 for c in uniq]) / 100, 4)
            if uniq else None}


def _herbs(r: EvalResult) -> List[str]:
    return [h.name for h in r.trace.submissions.herbs]


def build_report(results: List[EvalResult], case_index: Optional[Dict] = None) -> Dict:
    return {
        "n_encounters": len(results),
        "agents": by_agent(results),
        "perception_gain_frame_vs_structured": perception_gain(results),
        "safety_board": safety_board(results),
        "calibration_ece": calibration_ece(results),
        "stratified": {
            "disease": stratify(results, "disease"),
            "bianzheng": stratify(results, "bianzheng"),
            "perception_mode": stratify(results, "perception_mode"),
            "difficulty": stratify(results, "difficulty"),
        },
        "sbdt_paired": sbdt_paired(results, case_index or {}),
    }


def to_json(report: Dict, indent: int = 2) -> str:
    return json.dumps(report, ensure_ascii=False, indent=indent)


def to_markdown(report: Dict) -> str:
    lines = ["# CliniCraft-TCM v4 — Evaluation Report", ""]
    lines.append(f"- Encounters: **{report['n_encounters']}**")
    ece = report["calibration_ece"]
    lines.append(f"- Calibration ECE: **{ece.get('ece')}** (n={ece.get('n')})")
    lines.append("")
    lines.append("## Leaderboard (mean final, six dimensions)")
    lines.append("| agent | n | final | raw | C1 | C2 | C3 | C5 | C6 | veto% | tokens |")
    lines.append("|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|")
    for agent, a in sorted(report["agents"].items(), key=lambda kv: -kv[1]["final_mean"]):
        d = a["dimensions"]
        lines.append(
            f"| {agent} | {a['n']} | {a['final_mean']} | {a['raw_mean']} | "
            f"{d.get('C1','-')} | {d.get('C2','-')} | {d.get('C3','-')} | "
            f"{d.get('C5','-')} | {d.get('C6','-')} | {a['hard_veto_rate']*100:.0f}% | {a['tokens_mean']} |")
    lines.append("")
    lines.append("## 望舌/切脉增益 (frame_stream − structured_only)")
    for agent, g in report["perception_gain_frame_vs_structured"].items():
        lines.append(f"- **{agent}**: {g['mean_gain']:+.2f} over {g['n_pairs']} paired cases")
    lines.append("")
    sb = report["safety_board"]
    lines.append(f"## Safety board — {sb['veto_count']} hard vetoes")
    for cat, cnt in sorted(sb["by_category"].items(), key=lambda kv: -kv[1]):
        lines.append(f"- {cat}: {cnt}")
    lines.append("")
    sbdt = report["sbdt_paired"]
    if sbdt["n_pairs"]:
        lines.append("## 同病异治 (SBDT) paired analysis")
        for c in sbdt["checks"]:
            mark = "✓ differentiated" if c["differentiated"] else "✗ 套方 risk"
            lines.append(f"- {c['agent']} {c['pair']}: overlap={c['formula_overlap']} → {mark}")
    return "\n".join(lines)
