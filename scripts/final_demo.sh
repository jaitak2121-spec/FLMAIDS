#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export FLMAIDS_OUTPUT="${FLMAIDS_OUTPUT:-results/17_review}"
bash scripts/demo.sh --review "${1:-missing}"
