# FLMAIDS · Federated insider detection and data security

[Five independent synthetic companies](synthetic/companies_v1/README.md) · [Study 24 results and graph](results/24_companies/README.md)

**[Study 23 · Bagging validation and alert costs](results/23_bagging/README.md)** · [Graphs](results/23_bagging/operating_points.png) · [All scores](results/23_bagging/summary.csv)

The primary CERT result remains 98.72% balanced accuracy and 91.07% F1. Optimizing balanced accuracy alone reached 99.78% on CERT and 93.78% on synthetic clients, with substantially more false alarms. The application defaults are unchanged.

Five trusted departments train local XGBoost models. A coordinator receives encrypted model updates, builds the global detector and redistributes it. Employees receive a day-end risk score that drives monitoring, step-up or denial.

**[Directory tree and five-step demo](results/19_verification/README.md) · [Study 18 ZIP](results/FLMAIDS-Overleaf.zip) · [Run the demo](docs/application/README.md) · [Study 18 comparison](results/18_release/README.md) · [Manuscript audit](docs/application/CORRECTIONS.md) · [Research catalog](results/DEMO.md)**

[First-day detection, 900-tree comparison and five client feature files](results/21_bulk/README.md)

## Matched comparison · Study 20

[Results and figures](results/20_investigation/README.md) · [Paper PDF](results/20_investigation/paper.pdf) · [Overleaf ZIP](results/20_investigation/Overleaf.zip) · [MAIDS comparison](results/20_investigation/maids.csv) · [Five departments](synthetic/departments/README.md) · [Three independent replications](synthetic/replications/README.md)

**FedXgbBagging remains the parallel detector.** In the matched CERT replay, Bagging achieved 98.72% balanced accuracy and 91.07% F1 in 14.50 s with 130.53 MB of training traffic. Sequential FedXgbCyclic achieved 98.75% and 91.29% in 35.05 s with 207.50 MB. The 99.10% threshold analysis remains retrospective.

On the independent simulated departments, Bagging achieved 77.90% balanced accuracy and 62.16% F1. The new validation-selected Cyclic configuration reached 79.56% and 61.66%. It caught more malicious days at lower precision. [Paired intervals](results/20_investigation/paired.csv) include zero for the F1 differences. Use the [matched measurements](results/20_investigation/comparison.csv) for costs. Study 18 below retains the earlier client configuration and timings.

[Employee access and recovery](src/application/recovery.py) · [Hybrid TLS](src/security/tls.py) · [OpenSSL implementation](scripts/secure_tls.c) · [Secure demo](src/application/demo.py) · [Security results](results/20_investigation/security.csv)

## System architecture

![Data owners send local updates to a cloud coordinator. A risk engine and policy gate evaluate employee data access.](docs/application/architecture.png)

*Conceptual architecture supplied with the manuscript, Fig. 1.* The diagram shows FedAvg and FedProx as coordinator examples. The implementation uses FedXgbBagging for the live demo and compares FedXgbCyclic. The neural methods are screening controls. The employee gate distinguishes allow, monitor, step-up and deny. Mutual TLS is measured on the department links. Employee decisions execute locally.

## Quick start

From the repository root on the [supported macOS environment](docs/application/README.md), with Python 3.11, Homebrew OpenSSL 3 and libomp installed, run

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
bash scripts/flmaids.sh
```

Open the printed local file to filter the dashboard by department, replay training and download aggregate counts. [Saved example](results/18_release/dashboard.html) contains the actual seed 17 run. Download the HTML and open it locally. The simulation exchanges model updates through real TLS sockets on one host. No private CERT files are required.

The default withholds access after revocation without proof. For the optional scenario with simulated successful identity, MFA and administrator checks, use `bash scripts/flmaids.sh --simulate-review`. The [two-observation rule](src/application/recovery.py) reduced benign days blocked by prior holds from 1,583.7 to 175.0 but increased malicious days granted access from 42.7 to 45.7 per run. A real independent review service is required for deployment.

## Which results to cite

Use [Study 20](results/20_investigation/README.md) for the matched Bagging and Cyclic comparisons.

### Original matched evaluation · Study 18

**Bagging** means **FedXgbBagging**, the parallel method selected in the [application configuration](results/18_release/lock.json). **Cyclic** means **FedXgbCyclic**, the sequential comparator. The [last validation-only check](results/19_verification/validation_only.csv) is exploratory and leaves both reported detectors unchanged.

[Paper supplement](results/18_release/paper.pdf) · [Model and security results](results/18_release/README.md) · [Overleaf tables](results/18_release/tables.tex) · [Earlier ten-method screening](docs/daily/analysis/all-methods.csv)

**Use FedXgbBagging for parallel training.** Cyclic scored slightly higher on mean F1 and recall. Bagging trained faster and exchanged less data in every matched pair. The paired 95% intervals for the F1 difference include zero on CERT and the original clients. The validation-selected application trains on five independent simulations. The CERT reference uses a separate frozen detector.

| Test population and method | Balanced accuracy | Precision | Recall | F1 | Fit | Training payload |
|---|---:|---:|---:|---:|---:|---:|
| [CERT](results/18_release/cert.csv) · 900-tree Bagging | 98.72% | 86.01% | 97.50% | 91.07% | 13.27 s | 130.53 MB |
| CERT · 900-tree Cyclic | 98.75% | 86.14% | 97.54% | 91.29% | 32.32 s | 207.50 MB |
| [Departments](results/18_release/detection.csv) · 240-tree Bagging | 77.90% | 70.28% | 55.97% | 62.16% | 1.92 s | 23.21 MB |
| Departments · 240-tree Cyclic | 78.54% | 68.58% | 57.27% | 62.30% | 4.16 s | 47.19 MB |

Ten CERT assignments and five client seeds. [Pooled XGBoost](results/18_release/controls.csv) led the synthetic study at 68.54% F1 but requires centralized rows. On a [fresh simulated population](results/18_release/replication.csv) Cyclic achieved 66.09% F1 and Bagging 64.89%. The [99.10% CERT result](docs/blend/BALANCED.md) uses a retrospective threshold. The [90-tree detector](results/04_model_optimization/README.md) remains the efficiency reference.

![Independent client curves, convergence and scenarios](results/18_release/curves.png)

<details>
<summary>Historical synthetic studies and earlier budgets</summary>

[Previous comparison](results/17_review/README.md) used 240 trees for Bagging (79.94% balanced accuracy, 60.98% F1) and 480 for Cyclic (77.11%, 59.54%).

### Earlier synthetic experiments

| Experiment | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| [Original simulation](results/15_application/detection.csv) · 240-tree Bagging, 5 seeds | 77.43% | 46.70% | 55.32% | 50.44% |
| Original simulation · 480-tree Cyclic, 5 seeds | 76.25% | 44.84% | 52.99% | 48.04% |
| [With history](results/16_audit/detection.csv) · 240-tree Bagging, 5 seeds | 78.40% | 65.82% | 57.01% | 60.70% |
| With history · 480-tree Cyclic, 5 seeds | 80.44% | 61.30% | 61.17% | 60.89% |

The [earlier two-page supplement](results/16_audit/companion.pdf) covers the revised detector and security comparison. A [fresh simulation](results/16_audit/replication.csv) with frozen models and thresholds yielded 59.09% F1 for Bagging and 60.22% for Cyclic. Bagging reduced false alerts but caught fewer first positive days. Across five runs an average of 1,906.6 benign days remained blocked solely because of earlier revocations. [Review the limitations](results/16_audit/README.md) before using this prototype.

</details>

## Secure delivery

Twenty-one [matched runs](results/18_release/security.csv) preserved model and prediction digests. The demo keeps hybrid TLS connections open and verifies PSK resumption after planned disconnections. Model updates are sent only after authentication. The hybrid profile combines X25519 and ML-KEM-768 with ML-DSA-65 mutual authentication and AES-256-GCM. Employee risk never downgrades department security.

## Directory map

| Location | Contents |
|---|---|
| [synthetic/departments](synthetic/departments/README.md) | Five independent CSVs, samples, labels and generation assumptions |
| [src/application](src/application/core.py) | [Live coordinator](src/application/system.py), [selection](src/application/release.py), [controls](src/application/release_controls.py) and [temporal scoring](src/security/policy.py) |
| [src/security](src/security/tls.py) | [Native TLS](scripts/secure_tls.c), [employee recovery](src/application/recovery.py) and [integration tests](tests/test_application.py) |
| [results](results/README.md) | [Final tables](results/18_release/tables.tex), [detection plots](results/18_release/comparison.pdf), [security plots](results/18_release/security.pdf) and [statistics](results/18_release/summary.csv) |
| [docs/application](docs/application/README.md) | Protocol, reproduction, limitations and [paper corrections](docs/application/CORRECTIONS.md) |
| [Historical studies](results/historical/WORKFLOWS.md) | Earlier workloads, model configurations, contributor studies and source data |

## Contributors and provenance

- [Jai Tak](https://github.com/jaitak2121-spec) coordinated the [unified comparison](docs/team/REPORT.md), including the chronological benchmark, hybrid transport experiments and access-policy evaluation.
- Krish contributed the [balanced evaluation and four-tier workflow](krish/README.md) and [hybrid session prototype](hybrid_krish/README.md).
- [Anurag’s PR #1](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) introduced the shared FL and AEE implementation. The [reconciliation report](docs/team/RECONCILIATION.md) identifies code shared across the contributor snapshots.


<details>
<summary>Historical CERT screening · three seeds</summary>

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
