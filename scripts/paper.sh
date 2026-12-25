#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MPLCONFIGDIR="$PWD/data/mpl" MPLBACKEND=Agg
mkdir -p results/{paper,team,security} docs/paper
case "${1:---summarize}" in
  --full|--replay)
    if [[ -e results/paper/core.npy ]]; then
      echo "Use a clean checkout to avoid mixing cached studies." >&2
      exit 1
    fi
    if [[ ! -f data/unified/proposal.parquet ]]; then
      python -m src.unified.daily "$HOME/Downloads/r4.2.tar.bz2"
    fi
    if [[ ! -f results/security/pr-features.csv.gz ]]; then
      python -m src.team.reference
    fi
    python -m src.paper.study
    if [[ "$1" == --full ]]; then
      python -m src.paper.select
    else
      python -c 'from src.paper.evaluate import locked,SEEDS,BAG; from src.paper.study import batch; batch([(BAG,locked()["idx"],s) for s in SEEDS])'
    fi
    shasum -a 256 docs/paper/lock.json >results/paper/lock.sha256
    python -m src.paper.evaluate
    shasum -a 256 -c results/paper/lock.sha256
    bash scripts/build_security.sh
    python -m src.paper.security
    python -m src.paper.diagnostics
    ;;
  --summarize) ;;
  *) echo "Use --summarize, --replay or --full" >&2; exit 2 ;;
esac
python -m src.paper.stats
python -m src.paper.figures
