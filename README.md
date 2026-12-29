# FLMAIDS · Federated insider detection and data security

Five trusted departments train local XGBoost models. A coordinator receives encrypted model updates, builds the global detector and redistributes it. Employees receive a day-end risk score that drives monitoring, step-up or denial.

**[Run the demo](docs/application/README.md) · [Final comparison](results/17_review/README.md) · [Manuscript audit](docs/application/CORRECTIONS.md) · [Research catalog](results/DEMO.md)**

## System architecture

![Data owners send local updates to a cloud coordinator. A risk engine and policy gate evaluate employee data access.](docs/application/architecture.png)

*Conceptual architecture supplied with the manuscript, Fig. 1.* The diagram shows FedAvg and FedProx as coordinator examples. The implementation uses FedXgbBagging for the live demo and compares FedXgbCyclic. The neural methods are screening controls. The employee gate distinguishes allow, monitor, step-up and deny. Mutual TLS is measured on the department links. Employee decisions execute locally.

## Quick start

From the repository root on the [supported macOS environment](docs/application/README.md), with Python 3.11, Homebrew OpenSSL 3 and libomp installed, run

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
bash scripts/final_demo.sh
bash scripts/final_demo.sh simulated
```

The terminal shows each client's local row count, live training progress, review outcomes, alerts, handshake counts and integrity checks. This command trains from the included synthetic CSVs. It does not need private CERT files. The demonstration uses real loopback sockets and client workers on one host.

The first command keeps revoked accounts blocked without proof. The second simulates successful identity, MFA and administrator approvals at eligible low-risk requests. Across three seeds, mean benign days blocked by prior holds fell from 2,125.3 to 144.3. Malicious days granted access increased from 34.7 to 38.3. The [review workflow](src/application/recovery.py) requires an independent verifier before operational use.

## Which results to cite

[Final PDF](results/17_review/review.pdf) · [All costs and paired uncertainty](results/17_review/README.md) · [Overleaf tables](results/17_review/tables.tex)

**Keep FedXgbBagging for parallel operation.** With 900 trees each on CERT, Cyclic averaged 98.75% balanced accuracy and 91.29% F1 versus 98.72% and 91.07% for Bagging. The paired F1 difference (Bagging minus Cyclic) was −0.21 percentage points, with a 95% interval of −1.99 to +1.56. Bagging used 13.32 s and 130.53 MB per fit versus 31.06 s and 207.50 MB. On the independent clients, Bagging had higher mean recall and Cyclic had higher precision.

| Experiment | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| [Original CERT r4.2 benchmark](docs/blend/README.md) · 900-tree Bagging, 10 seeds | 98.72% | 86.01% | 97.50% | 91.07% |
| [CERT matched Cyclic](results/17_review/cert.csv) · 900 trees, 10 seeds | 98.75% | 86.14% | 97.54% | 91.29% |
| [Final independent clients](results/17_review/detection.csv) · 240-tree Bagging, 5 seeds | 79.94% | 62.19% | 60.13% | 60.98% |
| Final independent clients · 480-tree Cyclic, 5 seeds | 77.11% | 67.91% | 54.42% | 59.54% |

### Earlier synthetic experiments

| Experiment | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| [Original simulation](results/15_application/detection.csv) · 240-tree Bagging, 5 seeds | 77.43% | 46.70% | 55.32% | 50.44% |
| Original simulation · 480-tree Cyclic, 5 seeds | 76.25% | 44.84% | 52.99% | 48.04% |
| [With history](results/16_audit/detection.csv) · 240-tree Bagging, 5 seeds | 78.40% | 65.82% | 57.01% | 60.70% |
| With history · 480-tree Cyclic, 5 seeds | 80.44% | 61.30% | 61.17% | 60.89% |

The [earlier two-page supplement](results/16_audit/companion.pdf) covers the revised detector and security comparison. A [fresh simulation](results/16_audit/replication.csv) with frozen models and thresholds yielded 59.09% F1 for Bagging and 60.22% for Cyclic. Bagging reduced false alerts but caught fewer first positive days. Across five runs an average of 1,906.6 benign days remained blocked solely because of earlier revocations. [Review the limitations](results/16_audit/README.md) before using this prototype.

The synthetic data describes 506 employees across 133,716 active days. Its test population differs from CERT. The [99.10% CERT result](docs/blend/BALANCED.md) is a retrospective alternative threshold. The 90-tree model remains an [efficiency reference](results/04_model_optimization/README.md).

Both strategies received the same validation search. For an equal **120 trees per model**, [matched results](results/15_application/matched.csv) show 48.86% F1 for Bagging and 38.06% for Cyclic. The application uses the validation-selected ensemble and reports the subsequent EWMA decisions separately. Persistent revocation can block legitimate employees for many days. This research prototype needs operational review before deployment.

## Secure delivery

Twenty-one [matched runs](results/17_review/reviewed_security.csv) preserved model and prediction digests. The demo keeps hybrid TLS connections open and verifies PSK resumption after planned disconnections. Model updates are sent only after authentication. The hybrid profile combines X25519 and ML-KEM-768 with ML-DSA-65 mutual authentication and AES-256-GCM. Employee risk never downgrades department security.

## Directory map

| Location | Contents |
|---|---|
| [synthetic/departments](synthetic/departments/README.md) | Five independent CSVs, samples, labels and generation assumptions |
| [src/application](src/application/core.py) | [Live coordinator](src/application/demo.py), [selection](src/application/study.py), [controls](src/application/controls.py) and [temporal scoring](src/application/temporal.py) |
| [src/security](src/security/tls.py) | [Native TLS](scripts/secure_tls.c), [employee recovery](src/application/recovery.py) and [integration tests](tests/test_application.py) |
| [results](results/README.md) | [Final tables](results/17_review/tables.tex), [detection plots](results/17_review/comparison.pdf), [security plots](results/17_review/security.pdf) and [statistics](results/17_review/summary.csv) |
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
