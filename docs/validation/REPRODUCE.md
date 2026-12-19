# Reproduction guide

Use a fresh checkout of research-validation, Apple silicon, Python 3.11.15, Xcode command-line tools, Homebrew and uv. The scoped package versions are in [requirements.txt](../../requirements.txt). Obtain [CERT r4.2](https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247) under its terms. Place the main archive in Downloads. Keep raw data, keys, per-user records, checkpoints and predictions private. Allow several minutes for extraction and additional minutes for the benchmark. Commands assume the repository root.

~~~bash
brew install libomp openssl@3
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt
uv pip check
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MPLCONFIGDIR="$PWD/data/mpl" MPLBACKEND=Agg
mkdir -p data/raw results/validation docs/validation
curl -fLsS https://ndownloader.figshare.com/files/24857828 -o data/raw/answers.tar.bz2
python -m src.unified.daily "$HOME/Downloads/r4.2.tar.bz2"
python -m src.validation.raw "$HOME/Downloads/r4.2.tar.bz2"
python -m src.validation.bench
python -m src.validation.extend
python -m src.validation.prefix
python -m src.validation.local_steps
python -m src.validation.checks
python -m src.validation.eligibility
python -m src.validation.bridge
bash scripts/build_loopback.sh
python -m src.validation.security
python -m src.validation.stats
python -m src.validation.figures
python -m pytest -q
~~~

The second extraction is optional for a new run. It compares with the first frame. Use a dedicated checkout for new timings. Runners skip existing fit locks and may refresh evaluation times and public summaries. A changed implementation requires a fresh experiment directory. Keep Python assertions enabled. The socket test requires permission to bind loopback and OpenSSL 3.5+ with the hybrid group. The certificate helper assumes the Apple silicon Homebrew prefix. The seven-site bridge runs a separate scenario-stratified protocol.

The original audits require the corresponding historical local artifacts. Follow the [daily benchmark](../../README.md#run-the-user-day-benchmark), [full original study](../../docs/DAILY_PROTOCOL.md), [parallel follow-up](../daily/parallel/README.md) and [organizational study](../daily/org_aee/README.md) including all historical controls before running these commands in a separate checkout.

~~~bash
python -m src.validation.audit
python -m src.validation.transport_control
~~~

## File map

Each primary, repeat, cpu5, serial, offline and scale directory contains runs, clients and convergence CSVs. The second set of five seeds appears in repeat. Summary arm ten combines both sets of tree fits. Rates are fractions. Durations use seconds unless marked ns or us. Byte units are decimal in reports. Missing budget entries indicate a target was never reached. The private model files, score arrays and high-resolution request samples stay under results/validation. Public CSVs support aggregate checks. Regenerating curves or verifying individual predictions requires the source data or trusted local checkpoints. Model loading is restricted to locally generated artifacts.
