# FLMAIDS

Federated insider detection and risk-adaptive access control. The demo runs **five independent simulated companies** on one computer. No CERT download is required.

## Run the demo

On macOS with Homebrew, Python 3.11 and the command-line developer tools installed, run these commands from the repository root.

```sh
brew install openssl@3
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
bash scripts/flmaids.sh
open results/local_demo/dashboard.html
```

The [demo](src/application/system.py) verifies the CSVs, trains five clients in parallel, aggregates tree updates and checks model delivery, the validation threshold and test metrics against the saved seed-17 run. The dashboard shows the live run. The numbers below summarize five seeds.

| Company study | Accuracy | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Counts and history | 99.44% | 77.45% | 68.24% | 55.11% | 60.23% |
| **With context (default)** | **99.55%** | **82.30%** | **73.75%** | **64.77%** | **68.78%** |

[Study and chart](results/24_companies/README.md) · [Per-company results](results/24_companies/sites.csv) · [All results](results/README.md)

Each company keeps its own employee histories. The server aggregates two 120-tree FedXgbBagging models over 24 rounds each. Their mean probability is classified using a validation F1 threshold. Training covers January–August 2025, validation September–October and testing November–December. Only 176 of 22,947 test days are malicious. The results describe simulated employers and cannot predict performance on a new real company.

## Where to look

| Area | Files |
|---|---|
| Five client CSVs and schema | [Companies](synthetic/companies_v1/README.md) · [Generator](src/companies/generate.py) · [Splits and metrics](src/companies/protocol.py) |
| Model | [Local training and aggregation](src/application/core.py) · [Experiment](src/companies/experiment.py) |
| Security | [Employee recovery](src/application/recovery.py) · [Model transfer](src/application/demo.py) · [TLS](scripts/secure_tls.c) · [Separate L1/L2 workloads](synthetic/README.md) |
| CERT research | [Data preparation](docs/DATA.md) · [Initial benchmark](docs/daily/primary/results.md) · [900-tree study](docs/blend/README.md) |
| Contributors | [Attribution](results/12_paper_ready_results/CONTRIBUTIONS.md) · [Previous repository including retired departmental data](https://github.com/jaitak2121-spec/FLMAIDS/tree/68ea19f82dcfa7086d27e62a27036cf722ca1c10) |

The demo uses local TLS connections and day-end events. By default there is no reviewer. The optional `--simulate-review` flag simulates signed approvals for eligible requests. This can reduce persistent denials but assumes the reviewers correctly verify the employee. No external identity provider is involved.

Run `.venv/bin/python -m pytest -q tests` after building the demo. Keep generated dashboards, private CERT files and keys out of Git.
