#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
bash scripts/build_security.sh
"${PYTHON:-.venv/bin/python}" -m src.application.demo "$@"
