#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
export FLMAIDS_OUTPUT="${FLMAIDS_OUTPUT:-results/18_release}"
bash scripts/build_security.sh
"${PYTHON:-.venv/bin/python}" -m src.application.system "$@"
