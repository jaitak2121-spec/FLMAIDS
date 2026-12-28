# FLMAIDS
## Separate experiment · five synthetic FL clients

[Department datasets and generation protocol](synthetic/departments/README.md) · [Bagging vs Cyclic](results/14_synthetic_clients/README.md) · [Figure](results/14_synthetic_clients/comparison.png) · [Ten paired runs](results/14_synthetic_clients/runs.csv)

HR, Finance, IT, Operations and Sales have independent synthetic employee populations. This experiment uses 120 trees per method. Its results are separate from the primary CERT detector and the L1/L2 workflow studies.
## Demonstration directory map

Start with the [eight final comparisons](results/13_two_layer/README.md), then open the [complete results catalog](results/DEMO.md) for individual graphs, histograms, tables, PDFs and experimental CSVs. The catalog links to files in place so earlier studies remain reproducible.

| Repository path | What to open |
|---|---|
| [results/](results/README.md) | [All figures and data](results/DEMO.md) · [Historical studies](results/historical/README.md) |
| [results/01–04](results/01_dataset_and_methodology/README.md) | [ML benchmarks](results/02_centralized_and_federated_models/README.md) · [Cyclic vs Bagging](results/03_cyclic_vs_bagging/README.md) · [Optimization](results/04_model_optimization/README.md) |
| [results/05–07](results/05_cryptographic_benchmarks/README.md) | [Security methods](results/06_security_comparison/README.md) · [Employee policy](results/07_ewma_and_access_control/README.md) |
| [results/08–11](results/08_maids_vs_flmaids/README.md) | [Architecture](results/09_final_architecture/README.md) · [Statistics](results/10_statistical_analysis/README.md) · [Security validation](results/11_security_validation/README.md) |
| [results/12_paper_ready_results/](results/12_paper_ready_results/README.md) | Paper tables and earlier efficiency study |
| [results/13_two_layer/](results/13_two_layer/README.md) | [Inference](results/13_two_layer/inference.csv) · [L1 outcomes](results/13_two_layer/l1.csv) · [L2 timings](results/13_two_layer/l2.csv) · [Paired differences](results/13_two_layer/paired.csv) · [Latency histograms](results/13_two_layer/latency_histograms.pdf) |
| [docs/blend/](docs/blend/README.md) | [Primary 900-tree report](docs/blend/FLMAIDS_primary_results.pdf) · [Threshold audit](docs/blend/BALANCED.md) · [Research report](docs/paper/REPORT.md) |
| [synthetic/](synthetic/README.md) | [L1 requests](synthetic/l1_requests.csv) · [60 examples](synthetic/l1_sample.csv) · [L2 exchanges](synthetic/l2_exchanges.csv) · [85 examples](synthetic/l2_sample.csv) |
| [src/workloads/](src/workloads) | [L1 generator](src/workloads/access.py) · [L2 generator](src/workloads/transport.py) · [Dataset methodology](synthetic/README.md) · [Export and indexing](scripts/demo_index.py) |

The synthetic records test security workflows. CERT r4.2 supplies the detection evidence. Use **Raw** or **Download raw file** for the full CSVs if GitHub limits its preview.

## Two-layer security evaluation

[Eight paper tables and architecture](results/13_two_layer/README.md) · [Means and standard deviations](results/13_two_layer/summary.csv) · [Supplementary datasets and reproduction](synthetic/README.md) · [Figure](results/13_two_layer/workflows.pdf)

**CERT detection.** The 900-tree detector retained 98.72% balanced accuracy and 91.07% F1 across ten runs. The 90-tree alternative scored 94.61% and 86.91%. The separate 99.10% threshold analysis remains retrospective.

**Employee access (L1).** On 84,029 simulated requests, strict thresholds blocked 1.3 more misuse attempts per run than lenient thresholds, at the cost of 17.4 additional false denials. Misuse was drawn independently of employee behavior. Most misuse with valid permissions passed. MFA and administrator actions were simulated.

**Department communication (L2).** Across 45,000 verified loopback exchanges, persistent hybrid mutual TLS used the least traffic. On the same reconnect schedule, verified PSK saved 14.14 MB per 900 exchanges compared with fresh handshakes. Both security approaches kept employee risk out of TLS negotiation.

[Matched security comparison](results/13_two_layer/README.md#matched-security-comparison) · [Paired differences](results/13_two_layer/paired.csv)

| Synthetic workload | Static keys | Adaptive keys | Matched outcome |
|---|---:|---:|---|
| L1 lenient | 5.21 µs | 5.15 µs | 273.9 misuse attempts blocked, 202.4 false denials |
| L1 strict | 5.08 µs | 5.26 µs | 275.2 misuse attempts blocked, 219.8 false denials |
| L2 persistent | 1.130 ms | 1.108 ms | 2.17 MB overhead per 900 exchanges |
| L2 reconnect with PSK | 2.441 ms | 2.686 ms | 14.57 MB overhead per 900 exchanges |

L1 times measure mean request enforcement. L2 times measure mean exchange latency with identical TLS settings. Employee key handling runs outside the transport timer. L2 differences reflect run variability.

**Earlier comparison tables**

1. [All ten methods in the original IID and department benchmarks](results/12_paper_ready_results/FINAL_RESULTS.md#1-all-ten-methods)
2. [Matched FedXgbBagging versus FedXgbCyclic](results/12_paper_ready_results/FINAL_RESULTS.md#2-fedxgbbagging-versus-fedxgbcyclic)
3. [Both security approaches on the 900-tree blend](results/12_paper_ready_results/FINAL_RESULTS.md#3-static-hybrid-pq-tls-versus-risk-adaptive-hybrid-pqac)

**[Print the primary 900-tree results](docs/blend/FLMAIDS_primary_results.pdf)**

## Primary detector · 900-tree blend

**98.72% balanced accuracy, 86.01% precision, 97.50% recall and 91.07% F1.** Across both security approaches, all 40 training runs on the original ten seeds preserved the locked predictions. Persistent A/B training averaged 13.69/13.44 s with 139.83 MB. Both paired timing intervals include zero. Use persistent hybrid TLS, verified PSK on reconnect and a separate adaptive employee access gate.

**The primary model exceeded 97% balanced accuracy in 9 of 10 runs** (mean 98.72%, sample SD 1.07 percentage points). The separate 99.10% result uses a different threshold rule on the same previously examined days. [Balanced comparison and limitations](docs/blend/BALANCED.md) · [Per-run counts and scores](docs/blend/balanced_audit.csv)

[Matched results and graph](docs/blend/README.md) · [LaTeX](docs/blend/table.tex) · [Statistics](docs/blend/summary.csv)

![Matched 900-tree security comparison](docs/blend/comparison.png)

**[Print the earlier 90-tree comparison](results/12_paper_ready_results/print/FLMAIDS_results.pdf)** · [Preview pages and download tables](results/12_paper_ready_results/print/README.md)

**Federated insider detection for departments that keep their own training records.** Five sites build trees against a shared model, a trusted server assembles their updates and an employee service applies the resulting risk score at day end.

**[Open the central results dashboard](results/README.md)** · [Paper brief](results/12_paper_ready_results/FINAL_RESULTS.md) · [22 figure pairs](results/12_paper_ready_results/README.md) · [Methods](docs/paper/METHODS.md) · [Research log](RESEARCH_LOG.md)

## What the experiments show

The [results directory](results/README.md) brings together the complete experimental evidence. It links each study to its source CSVs, calibration rules, graph files, statistical estimates and reproduction instructions. The current study uses 10 matched department assignments on the same naturally imbalanced 2011 test days.

| New ten-seed comparison | Balanced accuracy | Precision | Recall | F1 | Fit time | Model |
|---|---:|---:|---:|---:|---:|---:|
| Central XGBoost, 120 | 98.15% | 96.71% | 96.31% | 96.51% | 1.707 s | 165 kB |
| FedXgbCyclic, 120 | 91.96% | 69.06% | 84.10% | 75.12% | 2.535 s | 153 kB |
| FedXgbBagging, 120 | 94.81% | 84.93% | 89.67% | 86.75% | 1.508 s | 195 kB |
| Selected FedXgbBagging, 90 | 94.61% | 85.24% | 89.26% | 86.91% | 0.720 s | 146 kB |

**Use the 90-tree model when communications or retraining cost dominates.** Five clients each add one tree per round. The selected 18-round design reduced mean fit time by 52.2%, exchange volume by 44.7% and model storage by 25.2% versus Bagging 120. Balanced accuracy fell 0.20 percentage points and process RSS rose from 1,023 to 1,029 MB. The [900-tree blend](results/04_model_optimization/README.md) is the primary accuracy-focused choice.

The pooled reference requires centralized records. The efficient federated model fell short of the 97% balanced accuracy and 90% F1 research goals. The published MAIDS paper uses a different prediction task.

[Detection evidence](results/02_centralized_and_federated_models/README.md) · [Optimization](results/04_model_optimization/README.md) · [Paired confidence intervals](docs/paper/summary.csv) · [MAIDS comparison](results/08_maids_vs_flmaids/README.md)

## Architecture · earlier 90-tree measurements

![FLMAIDS update delivery and employee controls](docs/paper/architecture.png)

**Department transport.** Keep mutually authenticated hybrid TLS 1.3 open and verify PSK resumption after interruptions. The trusted server checks model delivery. The registry uses X25519MLKEM768, ML-DSA-65 and AES-256-GCM for the selected profile. All 80 matched runs reproduced the frozen checkpoints and predictions. The two reconnect arms verified 1,700 resumptions.

| Connection schedule | Static hybrid A | Adaptive hybrid B | Traffic per fit |
|---|---:|---:|---:|
| Persistent | .700 s | .696 s | 10.185 MB |
| PSK reconnect each round | .724 s | .719 s | 11.435 MB |

**Employee access.** Use EWMA risk for allow, monitor, step-up or deny. Fixed session keys and tier-derived keys produced identical decisions and prompts. Mean denial counts were 217.8 malicious and 40.6 benign days per test window. The timing intervals overlap for both matched schedules. Persistent TLS with fixed session encryption and adaptive employee enforcement is the simpler measured design.

[Security arms and controls](results/06_security_comparison/README.md) · [Employee replay](results/07_ewma_and_access_control/README.md) · [Threat model](results/09_final_architecture/README.md)

## How we evaluated detection

CERT r4.2 yields 330,452 active account-days. We trained on 209,182 days through October 2010, calibrated on 37,241 November–December days and evaluated 84,029 days from 2011, including 244 malicious days. Balanced accuracy weights recall and specificity equally. All naturally occurring benign observations remain. The chronological window has appeared in prior studies.

The [locked study](docs/paper/lock.json) uses training-only scaling, account histories, five whole-department partitions and validation-selected cutoffs. By comparing serial and parallel training, testing smaller budgets and verifying the same predictions over eight delivery conditions, we measured which costs came from fitting, transport and employee decisions. Single-host loopback timings include desktop activity. Employee requests and approvals are simulated.

## Reproduce or review

With Python 3.11.15 and uv installed, the aggregate workflow requires no private CERT files.

~~~bash
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt -r configs/security/requirements.txt
bash scripts/paper.sh --summarize
python -m scripts.result_tables
python -m scripts.result_book
python -m scripts.verify_dashboard
~~~

Use the [full setup](docs/paper/METHODS.md) for native OpenSSL, authorized input paths and regression tests. In a clean checkout run `bash scripts/paper.sh --replay` to reproduce the locked model or `bash scripts/paper.sh --full` to repeat validation screening. [Dashboard reproduction](results/12_paper_ready_results/REPRODUCE.md) explains optional checkpoint replay and curve generation.

## Contributors and provenance

- [Jai Tak](https://github.com/jaitak2121-spec) coordinated the [unified comparison](docs/team/REPORT.md), including the chronological benchmark, hybrid transport experiments and access-policy evaluation.
- Krish contributed the [balanced evaluation and four-tier workflow](krish/README.md) and [hybrid session prototype](hybrid_krish/README.md).
- [Anurag’s PR #1](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) introduced the shared FL and AEE implementation. The [reconciliation report](docs/team/RECONCILIATION.md) identifies code shared across the contributor snapshots.

The canonical study lives in [src/paper](src/paper/study.py) with [the study configuration](configs/paper.json). [Contributor originals and all earlier studies](results/historical/README.md) remain available with their own operating points.

<details>
<summary>Earlier daily benchmark · original table for reproducibility</summary>

This three-seed account-day benchmark has its own operating rules and training budgets. [Original study](docs/daily/primary/README.md)

| Method | Clients | Accuracy | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR | Train s | Payload B | File B |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | Pooled | 0.9974 ± 0.0000 | 0.594 ± 0.000 | 0.348 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 | 0.982 ± 0.000 | 0.00069 ± 0.00000 | 5.327 ± 0.415 | 0 ± 0 | 45567 ± 0 |
| MLP | Pooled | 0.9692 ± 0.0047 | 0.062 ± 0.002 | 0.683 ± 0.115 | 0.114 ± 0.004 | 0.055 ± 0.002 | 0.941 ± 0.002 | 0.02995 ± 0.00508 | 0.632 ± 0.075 | 0 ± 0 | 7037 ± 0 |
| FedAvg | IID | 0.9403 ± 0.0329 | 0.027 ± 0.002 | 0.571 ± 0.352 | 0.050 ± 0.006 | 0.026 ± 0.005 | 0.914 ± 0.013 | 0.05860 ± 0.03406 | 0.698 ± 0.043 | 516600 ± 0 | 7037 ± 0 |
| FedAvg | Department non-IID | 0.9637 ± 0.0241 | 0.043 ± 0.008 | 0.495 ± 0.295 | 0.075 ± 0.013 | 0.033 ± 0.007 | 0.924 ± 0.012 | 0.03494 ± 0.02498 | 0.704 ± 0.063 | 516600 ± 0 | 7037 ± 0 |
| FedProx | IID | 0.9420 ± 0.0330 | 0.026 ± 0.004 | 0.552 ± 0.367 | 0.049 ± 0.009 | 0.025 ± 0.005 | 0.912 ± 0.014 | 0.05690 ± 0.03419 | 1.008 ± 0.137 | 516600 ± 0 | 7037 ± 0 |
| FedProx | Department non-IID | 0.9684 ± 0.0279 | 0.048 ± 0.032 | 0.363 ± 0.268 | 0.076 ± 0.037 | 0.035 ± 0.014 | 0.902 ± 0.023 | 0.02980 ± 0.02872 | 1.002 ± 0.084 | 516600 ± 0 | 7037 ± 0 |
| FedXgbCyclic | IID | 0.9954 ± 0.0008 | 0.252 ± 0.016 | 0.287 ± 0.137 | 0.255 ± 0.067 | 0.194 ± 0.045 | 0.970 ± 0.008 | 0.00253 ± 0.00124 | 1.316 ± 0.093 | 1746661 ± 52257 | 43591 ± 947 |
| FedXgbCyclic | Department non-IID | 0.9976 ± 0.0005 | 0.673 ± 0.215 | 0.374 ± 0.193 | 0.462 ± 0.172 | 0.390 ± 0.223 | 0.970 ± 0.023 | 0.00056 ± 0.00045 | 1.196 ± 0.036 | 1658895 ± 98699 | 40905 ± 2443 |
| FedXgbBagging | IID | 0.9922 ± 0.0038 | 0.152 ± 0.114 | 0.210 ± 0.074 | 0.147 ± 0.041 | 0.065 ± 0.035 | 0.922 ± 0.003 | 0.00551 ± 0.00400 | 1.224 ± 0.084 | 746582 ± 46531 | 40017 ± 1422 |
| FedXgbBagging | Department non-IID | 0.9924 ± 0.0058 | 0.357 ± 0.524 | 0.157 ± 0.056 | 0.163 ± 0.157 | 0.120 ± 0.134 | 0.934 ± 0.025 | 0.00512 ± 0.00581 | 1.306 ± 0.153 | 695675 ± 52936 | 38675 ± 1905 |

</details>
