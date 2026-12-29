#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
FLMAIDS_OUTPUT="$(mktemp -d "$PWD/results/audit-repeat.XXXXXX")"
export FLMAIDS_OUTPUT
echo "New results directory $FLMAIDS_OUTPUT"
python_bin="${PYTHON:-.venv/bin/python}"
"$python_bin" -m src.application.audit
"$python_bin" -m src.application.study evaluate
"$python_bin" -m src.application.temporal
"$python_bin" -m src.application.diagnostics
"$python_bin" -m src.application.replication
bash scripts/demo.sh --benchmark
bash scripts/demo.sh
"$python_bin" -m src.application.audit_report
