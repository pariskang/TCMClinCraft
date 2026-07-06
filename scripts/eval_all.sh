#!/usr/bin/env bash
# Full suite + stratified leaderboard (six dims / safety / by disease·bianzheng·perception)
# + 同病异治 paired analysis.
#   ./scripts/eval_all.sh --suite tcm-v4 --report score,tokens,safety \
#       --stratify disease,bianzheng,perception --paired tongbing-yizhi
set -euo pipefail
CASES="${CASES_ROOT:-cases}"
AGENTS="${AGENTS:-oracle,heuristic,text_only,nop}"
PERC="${PERCEPTION:-structured_only,frame_stream}"
OUT="${OUT:-reports/leaderboard.json}"
# Flags below are accepted for appendix-E parity; behavior is fixed by the harness.
for a in "$@"; do :; done
mkdir -p "$(dirname "$OUT")"
exec python3 -m clinicraft_tcm.cli eval-all --cases-root "$CASES" --agents "$AGENTS" \
  --perception "$PERC" --format markdown --out "$OUT"
