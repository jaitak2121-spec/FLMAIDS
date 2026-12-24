#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MPLCONFIGDIR="$PWD/data/mpl" MPLBACKEND=Agg
mkdir -p results/team results/security docs/team
if [ -f docs/team/models.csv ]; then
 echo "Use a disposable checkout. Move docs/team/*.csv aside to run again." >&2
 exit 1
fi
if [ ! -f data/unified/proposal.parquet ]; then
 python -m src.unified.daily "$HOME/Downloads/r4.2.tar.bz2"
fi
if [ ! -x data/FedTree/build/bin/DailyScore ]; then bash scripts/build_daily.sh; fi
bash scripts/build_security.sh
python -m pytest -q tests
python -m pytest -q krish/tests
uv pip install --target results/team/legacy 'pqcrypto==1.0.0' --no-deps
PYTHONPATH="$PWD/results/team/legacy" python -m pytest -q hybrid_krish/tests
python -m src.team.reference
(cd hybrid_krish && PYTHONPATH="$PWD/../results/team/legacy" python -m flmaids.run_hybrid_benchmark --features ../results/security/pr-features.csv.gz --out ../results/team/archive)
cp results/team/unseen.csv docs/team/reference.csv
cp results/team/unseen_policy.csv docs/team/reference_policy.csv
cp results/team/archive/table1*.csv docs/team/application.csv
python -m src.team.models
python -m src.team.transport --smoke
python -m src.team.transport
python -m src.team.service
python -m src.team.components
python -m src.team.extension
python -m src.team.all_access
python -m src.team.report
