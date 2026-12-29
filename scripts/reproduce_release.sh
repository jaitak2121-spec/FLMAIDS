#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
FLMAIDS_OUTPUT="$(mktemp -d "$PWD/results/release-repeat.XXXXXX")"
export FLMAIDS_OUTPUT
echo "Isolated output $FLMAIDS_OUTPUT"
py="${PYTHON:-.venv/bin/python}"
"$py" -m src.application.release select
"$py" -m src.application.release evaluate
"$py" -m src.application.release_controls
"$py" -m src.application.release_diagnostics
bash scripts/flmaids.sh --benchmark
bash scripts/flmaids.sh --dashboard "$FLMAIDS_OUTPUT/dashboard.html"
if [[ "${1:-}" == "--with-cert" ]]; then
    "$py" -m src.application.cert_comparison
else
    cp results/18_release/cert.csv "$FLMAIDS_OUTPUT/cert.csv"
fi
"$py" -m src.application.release_report
