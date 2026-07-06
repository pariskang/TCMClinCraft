#!/usr/bin/env bash
# Run one case with a built-in agent (oracle / nop / heuristic / text_only).
#   ./scripts/run.sh -p cases/泄泻/TCM-SPLEEN-00761 --agent oracle
#   ./scripts/run.sh -p cases/泄泻/TCM-SPLEEN-00761 --agent nop
set -euo pipefail
exec python3 -m clinicraft_tcm.cli run "$@"
