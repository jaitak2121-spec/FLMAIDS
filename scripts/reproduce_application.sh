#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
export FLMAIDS_OUTPUT="$(mktemp -d "$PWD/results/application-repeat.XXXXXX")"
echo "New results directory $FLMAIDS_OUTPUT"
python_bin="${PYTHON:-.venv/bin/python}"
"$python_bin" -m src.application.study tune
"$python_bin" -m src.application.study evaluate
"$python_bin" -m src.application.matched
"$python_bin" -m src.application.controls
"$python_bin" -m src.application.temporal
bash scripts/demo.sh --benchmark
"$python_bin" -m src.application.report
