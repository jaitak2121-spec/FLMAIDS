# Research log · 15 December 2026

## 1. Inspection

Ran sw_vers, uname, sysctl, df, tool inventory, pdf2txt.py, tar and md5. Empty initial workspace. Found all four PDFs in Downloads and extracted temporary text outside Git. macOS 27.2.1, M2 arm64, 8 CPU cores, 16 GiB memory, 28 GiB free. Default Python 3.13.7. Chose installed 3.11.15 for wheel compatibility. MAIDS extension unavailable. Proceeded with a documented adaptation.

## 2. Environment

Initialized main with git init. Created .gitignore and a uv venv. Installed flwr[simulation], Ray and CPU libraries. The initial offline compile lacked cached metadata. Resolved against installed pins online in requirements.txt. uv pip check passed. The final lock excludes temporary paper and archive utilities unrelated to reproduction.

## 3. Data

Verified both archives against the public catalog. Streamed via src/preprocessing/scan.py with indexed-bzip2 on Python 3.13 during dependency setup. Python 3.11 has the same reader version. Produced local audit, 1,000 user vectors, and six manifests during training. See docs/DATA.md. The separate answer key resolved the label dependency. Selected five clients and three stratified seeds.

## 4–6. Models and smoke test

Created src/models, centralized, evaluation and federated modules. Ran python -m src.run --smoke. Initial XGBoost reload crashed with concurrent OpenMP threads. Setting OMP_NUM_THREADS=1 before imports fixed it. Flower's local transport initially lacked runtime identity. Added explicit context and reran both strategies. Two successful rounds used 103,320 payload bytes for FedAvg and 9,891 for cyclic. This tiny CPU workload justified 20 rounds with small checkpoints.

## 7. Comparison

Ran python -m src.run, then repeated into results/repeat. All 18 prediction arrays matched exactly. Nine additional unweighted tree controls separated some class-weight effects. Six pytest cases passed, including unequal-size aggregation, cyclic prefix preservation and user disjointness. Typer emitted two Click deprecation warnings. No tuning used the holdout.

## 8. FedTree

Docker daemon unavailable. Built upstream CPU source natively with scripts/build_fedtree.sh, Apple Clang, CMake 4.5.1 and NTL 11.6.0. An older Thrust macro blocked compilation. After the compatibility definition, evaluation trapped during cleanup. Added a virtual destructor and raw-margin export in scripts/instrument.py. Six runs completed via python -m src.federated.fedtree.run. The study does not validate distributed execution or cryptographic modes.

## 9. Reports

Ran python -m src.evaluation.report and scripts/verify_results.py. Generated 24 main rows, nine plots, means and sample standard deviations. See docs/RESULTS.md for estimates and limitations. Investigate the large positive-class degradation of FedAvg under skew with independently varied site sizes and class proportions.

## 10. Security

Reviewed Flower, NIST and OpenSSL guidance. Wrote src/security/README.md. No transport or cryptographic protection was deployed. Prioritize an isolated authenticated pilot before evaluating privacy budgets.

## 11. Repository

Installed GitHub CLI. gh auth status reported no signed-in host. Local Git commits use a project alias. Reviewed tracked paths, file sizes, ignore rules and history. Private creation and push require authenticated GitHub CLI. No data, model, private paper or personal identity belongs in the remote.

## Independent daily extension · 15 December 2026

Created benchmark/unified-user-day from a2a4818. The independent protocol uses day-end counts, same-account observables, chronological validation and unseen future dates. No teammate scores or preprocessing were used. Reviewed the official key and excluded 50 cross-account observables from positive attribution. Kept the original training and reporting paths intact.

After synthetic tests caught unsupported negative booster slicing, the bagging client used an explicit nonnegative tree index. A one-example final batch in the seed 29 department split exposed NumPy scalar indexing. Indexing the label tensor fixed the error. Added a regression test, resumed the incomplete combination and kept completed fits. Seed processes overlapped on the M2 host. Final verification passed 22 tests, replayed all 108 candidate checkpoints and checked all 54 held-out prediction vectors. Typer produced two Click deprecation warnings. See [the report](docs/daily/REPORT.md) for uncertainty and limitations.
