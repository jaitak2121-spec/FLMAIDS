# FLMAIDS

A reproducible CPU benchmark for retrospective insider detection on CMU CERT r4.2. The research question is how much detection quality, model size and communication change when simulated sites train on separate user records. This is an academic prototype. It does not reproduce the proprietary details of an extended MAIDS dataset or establish deployment privacy.

**First result.** Across three seeds, cyclic XGBoost reached mean insider F1 of .826 on approximately IID clients and .851 under label and size skew. Pooled XGBoost reached .904. See [all results and caveats](docs/RESULTS.md), [data analysis](docs/DATA.md), [learning guide](LEARNING_GUIDE.md), [research log](RESEARCH_LOG.md) and [security roadmap](src/security/README.md).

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

Future work includes the teammate's [FedProx](src/federated/fedprox/README.md) and [bagging](src/federated/fedxgb_bagging/README.md) extensions, forward-time evaluation, inner validation, a larger seed study and authenticated distributed execution. Thanks to the academic supervision and student research team, CMU CERT and the upstream authors. Third-party projects remain under their respective licenses.
