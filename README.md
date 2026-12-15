# FLMAIDS

An independent benchmark of ten methods for detecting insider activity in CMU CERT r4.2. Each decision covers one active account at the end of a day. The [earlier user-level study](#earlier-user-level-study) remains available below.

[Detailed analysis](docs/daily/analysis/README.md) · [Research report](docs/daily/REPORT.md) · [Protocol](docs/DAILY_PROTOCOL.md) · [Reproduce the benchmark](#run-the-user-day-benchmark) · [Research log](RESEARCH_LOG.md) · [Three-method figure](docs/daily/assigned/README.md)

## User-day benchmark

**FedXgbCyclic had the highest mean federated F1 with department clients (0.462 ± 0.172). FedTree led with randomly assigned users (0.278 ± 0.051).** Under department assignment, cyclic boosting missed about 153 of 244 positive days on average. FedYogi caught more positives but generated about 5,645 false alarms against 47 for cyclic boosting. These are candidates for further research.

![Insider recall, F1 and PR-AUC by client assignment](docs/daily/figures/distribution.png)

### Test results

Five clients trained on 209,182 active days. November–December 2010 validation data selected the learning rate and F1 threshold. The shared test period from January to May 2011 contains 84,029 days, including 244 positives. The same employees may recur across time windows. This measures same-day detection, not advance warning.

Means ± sample SD use seeds 17, 29 and 43. IID denotes random assignment of whole users. Department denotes non-IID assignment of whole departments. Pooled results use all training rows.

| Method | Assignment | Recall | F1 | PR-AUC |
|---|---|---:|---:|---:|
| XGBoost | Pooled | 0.348 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 |
| MLP | Pooled | 0.683 ± 0.115 | 0.114 ± 0.004 | 0.055 ± 0.002 |
| FedAvg | IID | 0.571 ± 0.352 | 0.050 ± 0.006 | 0.026 ± 0.005 |
| FedAvg | Department | 0.495 ± 0.295 | 0.075 ± 0.013 | 0.033 ± 0.007 |
| FedProx | IID | 0.552 ± 0.367 | 0.049 ± 0.009 | 0.025 ± 0.005 |
| FedProx | Department | 0.363 ± 0.268 | 0.076 ± 0.037 | 0.035 ± 0.014 |
| FedXgbBagging | IID | 0.210 ± 0.074 | 0.147 ± 0.041 | 0.065 ± 0.035 |
| FedXgbBagging | Department | 0.157 ± 0.056 | 0.163 ± 0.157 | 0.120 ± 0.134 |
| FedXgbCyclic | IID | 0.287 ± 0.137 | 0.255 ± 0.067 | 0.194 ± 0.045 |
| FedXgbCyclic | Department | 0.374 ± 0.193 | 0.462 ± 0.172 | 0.390 ± 0.223 |
| FedYogi | IID | 0.598 ± 0.171 | 0.085 ± 0.086 | 0.038 ± 0.037 |
| FedYogi | Department | 0.710 ± 0.024 | 0.066 ± 0.032 | 0.032 ± 0.020 |
| FedNova | IID | 0.572 ± 0.354 | 0.050 ± 0.006 | 0.026 ± 0.005 |
| FedNova | Department | 0.499 ± 0.270 | 0.065 ± 0.018 | 0.030 ± 0.007 |
| Federated autoencoder | IID | 0.454 ± 0.115 | 0.021 ± 0.001 | 0.008 ± 0.001 |
| Federated autoencoder | Department | 0.374 ± 0.006 | 0.019 ± 0.000 | 0.008 ± 0.000 |
| FedTree | IID | 0.255 ± 0.092 | 0.278 ± 0.051 | 0.312 ± 0.028 |
| FedTree | Department | 0.184 ± 0.050 | 0.253 ± 0.033 | 0.241 ± 0.052 |

[All metrics with SD](docs/daily/summary.csv) · [54 selected runs](docs/daily/runs.csv) · [Validation histories](docs/daily/validation.csv) · [Client counts](docs/daily/clients.csv)

### Figures

The full [figure guide](docs/daily/REPORT.md#figure-guide) explains interpolation, uncertainty and cost accounting. FedTree uses an in-memory communication estimate. Flower counts encoded model arrays. Neither measures network traffic.

<details>
<summary>Ranking and convergence</summary>

![Precision–recall curves](docs/daily/figures/precision-recall.png)

![ROC curves](docs/daily/figures/roc.png)

![Validation convergence](docs/daily/figures/validation.png)

</details>

<details>
<summary>Scenarios and errors</summary>

![Recall by scenario](docs/daily/figures/scenarios.png)

![Confusion counts](docs/daily/figures/confusion.png)

</details>

<details>
<summary>Communication, training time and model size</summary>

![Communication volume](docs/daily/figures/communication.png)

![Training time](docs/daily/figures/time.png)

![Saved model size](docs/daily/figures/size.png)

![F1 versus communication cost](docs/daily/figures/tradeoff.png)

</details>

### Run the user-day benchmark

From the project root on macOS arm64, install Apple command-line tools, Homebrew and uv. Obtain the original archive from [CMU](https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247) under its terms. Keep all native builds and input files local. Use a dedicated checkout for FedTree.

```bash
brew install libomp cmake gmp ntl
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt
mkdir -p data/raw results
curl -fLsS https://ndownloader.figshare.com/files/24857828 -o data/raw/answers.tar.bz2
bash scripts/build_daily.sh
python -m src.unified.daily "$HOME/Downloads/r4.2.tar.bz2"
python -m pytest -q
python -m src.unified.run
python -m src.unified.audit
MPLCONFIGDIR="$PWD/data/mpl" python -m src.unified.figures
```

The pinned CPU build requires the upstream FedTree checkout under data/FedTree. The daily extractor streams the original archive independently of the older user-level scan. The [configuration](configs/daily.json) defines the split and budgets. The runner resumes complete method/seed combinations. For a scratch run use `python -m src.unified.run --methods FedAvg --seeds 17 --root results/scratch`. Use a fresh folder after code changes. The audit and plotting commands expect the complete default run, write aggregate tables and 300 dpi PNGs to docs/daily, and keep editable SVGs in results/daily/vector. The audit loads only trusted locally generated checkpoints. Never commit data/ or results/.

## Earlier user-level study

A reproducible CPU benchmark for retrospective insider detection on CMU CERT r4.2. The research question is how much detection quality, model size and communication change when simulated sites train on separate user records. This is an academic prototype. It does not reproduce the proprietary details of an extended MAIDS dataset or establish deployment privacy.

[Setup](#local-setup) · [Run experiments](#experiments) · [Data audit](docs/DATA.md) · [Learning guide](LEARNING_GUIDE.md) · [Research log](RESEARCH_LOG.md) · [Security roadmap](src/security/README.md)

## Experimental results

**FedXgbCyclic had the highest mean insider F1 among the federated methods** on both approximately IID clients (0.826) and clients with unequal sizes and insider proportions (0.851). Centralized XGBoost reached 0.904. With skewed clients, FedAvg accuracy rose from 70% to 90% while insider recall fell from 81% to 26%.

The table averages 24 runs across eight configurations and three seeds (17, 29 and 43). For each seed, all methods used the same 800 training users and 200 held-out users. Each holdout had **14 insiders**, so one additional miss changes recall by 7.14 percentage points on that split. These results measure retrospective detection on CERT r4.2. They do not establish early warning performance.

| Model | Training data | Recall | F1 | PR-AUC | Precision | False positive rate | Accuracy |
|---|---|---:|---:|---:|---:|---:|---:|
| XGBoost | Centralized | 1.000 | 0.904 | 0.993 | 0.825 | 1.61% | 98.50% |
| MLP | Centralized | 0.810 | 0.591 | 0.635 | 0.466 | 6.99% | 92.17% |
| FedXgbCyclic | IID | 0.905 | 0.826 | 0.922 | 0.762 | 2.15% | 97.33% |
| FedXgbCyclic | Non-IID | 0.952 | 0.851 | 0.917 | 0.771 | 2.15% | 97.67% |
| FedAvg | IID | 0.810 | 0.273 | 0.337 | 0.165 | 30.82% | 70.00% |
| FedAvg | Non-IID | 0.262 | 0.147 | 0.263 | 0.102 | 5.20% | 90.00% |
| FedTree | IID | 0.405 | 0.503 | 0.638 | 0.675 | 1.61% | 94.33% |
| FedTree | Non-IID | 0.405 | 0.503 | 0.638 | 0.675 | 1.61% | 94.33% |

Recall, F1 and precision refer to the insider class at a fixed threshold of 0.5. PR-AUC integrates the precision–recall curve across thresholds. All tree models used 40 trees of maximum depth three. FedTree used unweighted logistic loss. See the [full report](docs/RESULTS.md) for unweighted XGBoost controls, runtime, model size and measurement limits.

### Effect of client distribution

![Mean insider recall, F1 and PR-AUC for five IID and non-IID clients](docs/figures/partition.png)

### Training over 20 Flower rounds

FedAvg updates all five clients in each round. FedXgbCyclic visits one client and adds two trees. The table reports the final round, even when an earlier round scored higher.

![Mean F1 and PR-AUC by round for FedAvg and FedXgbCyclic under both partition schemes](docs/figures/convergence.png)

<details>
<summary>Communication costs</summary>

FedXgbCyclic exchanged 0.787 MB per IID run and 0.748 MB per non-IID run on average. FedAvg exchanged 1.033 MB in each setting. Flower counts serialized model arrays in both directions. FedTree estimates in-memory histogram and tree transfers across 120 level exchanges. These figures exclude network overhead and use different accounting methods.

![Mean payload in decimal MB, distinguishing Flower array counts from FedTree memory estimates](docs/figures/communication.png)

</details>

### Precision–recall curves and confusion matrices

The dotted line marks the 7% insider prevalence. In each matrix, rows show actual labels and columns show predictions. Class 1 denotes an insider. The lower-left cell counts missed insiders.

<details>
<summary>Seed 17 · All eight configurations</summary>

![Precision–recall curves for seed 17](docs/figures/pr-17.png)

![Confusion matrices for the 200 held-out users in seed 17](docs/figures/confusion-17.png)

</details>

<details>
<summary>Seed 29 · All eight configurations</summary>

![Precision–recall curves for seed 29](docs/figures/pr-29.png)

![Confusion matrices for the 200 held-out users in seed 29](docs/figures/confusion-29.png)

</details>

<details>
<summary>Seed 43 · All eight configurations</summary>

![Precision–recall curves for seed 43](docs/figures/pr-43.png)

![Confusion matrices for the 200 held-out users in seed 43](docs/figures/confusion-43.png)

</details>

## Local setup

Tested on Apple Silicon, Python 3.11.15, uv, Apple Clang and Homebrew. The lock targets macOS arm64. Run commands from the repository root. Use a fresh checkout for a new experiment series.

```bash
brew install libomp
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt
uv pip check
mkdir -p data/raw results
curl -fLsS https://ndownloader.figshare.com/files/24857828 -o data/raw/answers.tar.bz2
python -m src.preprocessing.scan "$HOME/Downloads/r4.2.tar.bz2"
python -m pytest -q
python -m src.run --smoke
python -m src.run
```

Obtain r4.2.tar.bz2 from [CMU](https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247) under its terms. Supply its actual location above. The reader checks its MD5, decompresses in parallel and accumulates counts in memory. The raw archive stays where it is. Keep data/, results/, local documents and environment files outside source control.

The offline preparation stage produces training-only scaling, partitions and a shared user holdout. The central trainer reads the pooled partition. Flower strategies select clients and aggregate replies through an in-process message loop. Each client fit reads its assigned shard only. A separate evaluator scores the global model. Ray is installed with Flower simulation support but unused. This transport implements a minimal Grid interface and sets Flower 1.46 TaskIdentity explicitly. Recheck that internal dependency when upgrading.

## Experiments

```bash
python -m src.run --methods mlp --out results/central-mlp
python -m src.run --methods xgb --out results/central-xgb
python -m src.run --methods fedavg --out results/avg
python -m src.run --methods cyclic --out results/cyclic
python -m src.run --methods xgb cyclic --unweighted
brew install cmake gmp ntl
bash scripts/build_fedtree.sh
python -m src.federated.fedtree.run
MPLCONFIGDIR="$PWD/data/mpl" python -m src.evaluation.report
python -m src.run --out results/repeat
python scripts/verify_results.py
```

The report reads the complete default run in results/main and optionally fedtree.csv. It writes all.csv, means.csv, std.csv, three seed-specific pairs of precision–recall and confusion plots, plus convergence, partition and communication plots. The replay checker assumes the default five clients and 20 rounds. Individual runs write configurations, round histories and checkpoints. FedTree records run.conf, a native log, scores and final model. Its build instruments the ignored checkout. Use a fresh dedicated clone there.

Edit a copy of configs/default.json and pass `--config path.json --out results/new-study` to src.run. Use a positive number of rounds, at least two clients and a positive Dirichlet alpha. The FedTree runner takes a positional JSON path and writes to results/main. Avoid mixing configurations in one report. Default MLP widths are 32 and 16, batch 32, Adam learning rate .005, two local epochs and all clients per round. The classification threshold is .5 throughout.

## Research context and next work

[MAIDS](https://doi.org/10.1007/s10586-023-04263-9) describes agent evaluation and XGBoost prediction on an extended 10,000-agent, three-category dataset. Sections 7.3–7.5 describe request and history attributes, comparisons and parameter sweeps. The preprocessing discussion includes missing-value handling, one-hot encoding and min–max normalization. We lack the extension, complete construction rules and exact split. This study uses numeric event proxies, training-only normalization, two labels and histogram trees. It omits the unknown class, access-control decisions, job categories and prior leak history.

[McMahan et al.](https://arxiv.org/abs/1602.05629) motivate example-weighted local training. [Li et al.](https://arxiv.org/abs/1812.06127) introduce a proximal penalty for heterogeneous clients. [Beutel et al.](https://arxiv.org/abs/2007.14390) describe Flower's client and server abstractions. Implementation references include [Flower PyTorch](https://flower.ai/docs/framework/tutorial-quickstart-pytorch.html), [XGBoost examples](https://flower.ai/docs/examples/xgboost-comprehensive.html), [FedXgbCyclic](https://flower.ai/docs/framework/ref-api/flwr.serverapp.strategy.FedXgbCyclic.html), [PyTorch weighted BCE](https://docs.pytorch.org/docs/stable/generated/torch.nn.modules.loss.BCEWithLogitsLoss.html), [XGBoost](https://xgboost.readthedocs.io/en/stable/python/python_api.html) and [FedTree](https://github.com/Xtra-Computing/FedTree).

The independent daily pipeline above implements FedProx and bagging separately from this historical runner. Future work includes rolling time windows, a larger seed study and authenticated distributed execution. Thanks to the academic supervision and student research team, CMU CERT and the upstream authors. Third-party projects remain under their respective licenses.
