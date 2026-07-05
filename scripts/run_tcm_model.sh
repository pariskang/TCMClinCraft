#!/usr/bin/env bash
# Evaluate a TCM model under the active-four-diagnostics setting (must 望舌/切脉).
#   ./scripts/run_tcm_model.sh --model <tcm-mm-llm> --perception frame_stream -p cases/<...>
# Requires: pip install "clinicraft-tcm[judge]" and ANTHROPIC_API_KEY (or wire your backend).
set -euo pipefail
MODEL="${MODEL:-claude-sonnet-5}"
ARGS=()
PATHP=""
PERC="frame_stream"
while [[ $# -gt 0 ]]; do
  case "$1" in
    --model) MODEL="$2"; shift 2;;
    -p|--path) PATHP="$2"; shift 2;;
    --perception) PERC="$2"; shift 2;;
    *) ARGS+=("$1"); shift;;
  esac
done
exec python3 -m clinicraft_tcm.cli run -p "$PATHP" --agent model --model "$MODEL" \
  --perception "$PERC" "${ARGS[@]}"
