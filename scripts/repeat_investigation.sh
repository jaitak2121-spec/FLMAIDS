#!/bin/bash
# Use an isolated destination even if variables from a previous run are set.
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
FLMAIDS_OUTPUT="$(mktemp -d "$PWD/results/inquiry-XXXXXX")"
export FLMAIDS_OUTPUT
echo "Writing to $FLMAIDS_OUTPUT"
py="${PYTHON:-.venv/bin/python}"
"$py" -m src.investigation.search
"$py" -m src.investigation.audit
"$py" -m src.investigation.evaluate
"$py" -m src.investigation.diagnostics
bash scripts/flmaids.sh --dashboard "$FLMAIDS_OUTPUT/dashboard.html"
bash scripts/flmaids.sh --benchmark
if [[ "${1:-}" == "--with-cert" ]]; then
    "$py" -m src.investigation.cert
else
    cp results/20_investigation/{cert,cert_curves}.csv "$FLMAIDS_OUTPUT/"
fi
"$py" -m src.investigation.report
