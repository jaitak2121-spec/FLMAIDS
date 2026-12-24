#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MPLCONFIGDIR="$PWD/data/mpl" MPLBACKEND=Agg
mkdir -p results/{team,security,final} docs/final
if [[ "${1:-}" != "--summarize" ]]; then
  if [[ ! -f data/unified/proposal.parquet ]]; then
    python -m src.unified.daily "$HOME/Downloads/r4.2.tar.bz2"
  fi
  if [[ ! -f results/security/pr-features.csv.gz ]]; then
    python -m src.team.reference
  fi
  bash scripts/build_security.sh
  python -m src.team.final run
  cp results/final/runs120.csv docs/final/transport_seeds.csv
  python -m src.team.final_access
  python -m src.team.sweep
fi
python -m src.team.final_stats
