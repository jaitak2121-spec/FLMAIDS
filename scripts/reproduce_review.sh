#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
FLMAIDS_OUTPUT="$(mktemp -d "$PWD/results/review-repeat.XXXXXX")"
export FLMAIDS_OUTPUT
echo "Isolated output $FLMAIDS_OUTPUT"
python_bin="${PYTHON:-.venv/bin/python}"
"$python_bin" -m src.application.variation
"$python_bin" -m src.application.study evaluate
bash scripts/final_demo.sh missing
bash scripts/final_demo.sh simulated
bash scripts/demo.sh --benchmark --review simulated
if [[ "${1:-}" == "--with-cert" ]]; then
    "$python_bin" -m src.application.cert_comparison
else
    cp results/17_review/cert.csv "$FLMAIDS_OUTPUT/cert.csv"
fi
"$python_bin" -m src.application.final_report
