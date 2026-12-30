# FLMAIDS · Verified comparisons

[Results dashboard](../README.md) · [Primary print edition](../../docs/blend/FLMAIDS_primary_results.pdf)

## 1. All ten methods

This is the original three-seed benchmark, with each method scored on the same test days. The pooled XGBoost and MLP results appear in both partitions for reference. All percentages are means in their own study. Balanced accuracy is recomputed from recall and false-positive rate for each seed before averaging.

### IID

| Method | Accuracy | Balanced acc. | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR | Train s | Payload MB | Model kB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | 99.74% | 67.38% | 59.44% | 34.84% | 43.93% | 0.5610 | 0.9820 | 0.0692% | 5.327 | 0.000 | 45.6 |
| MLP | 96.92% | 82.66% | 6.23% | 68.31% | 11.40% | 0.0554 | 0.9409 | 2.9950% | 0.632 | 0.000 | 7.0 |
| FedAvg | 94.03% | 75.62% | 2.69% | 57.10% | 5.04% | 0.0265 | 0.9137 | 5.8602% | 0.698 | 0.517 | 7.0 |
| FedProx | 94.20% | 74.75% | 2.61% | 55.19% | 4.88% | 0.0254 | 0.9118 | 5.6904% | 1.008 | 0.517 | 7.0 |
| FedXgbBagging | 99.22% | 60.24% | 15.19% | 21.04% | 14.66% | 0.0653 | 0.9219 | 0.5510% | 1.224 | 0.747 | 40.0 |
| FedXgbCyclic | 99.54% | 64.22% | 25.15% | 28.69% | 25.48% | 0.1943 | 0.9699 | 0.2526% | 1.316 | 1.747 | 43.6 |
| FedYogi | 92.26% | 76.09% | 5.19% | 59.84% | 8.49% | 0.0377 | 0.8969 | 7.6501% | 0.717 | 0.517 | 7.0 |
| FedNova | 94.02% | 75.68% | 2.69% | 57.24% | 5.04% | 0.0264 | 0.9136 | 5.8754% | 0.737 | 0.517 | 7.0 |
| Autoencoder | 87.36% | 66.42% | 1.05% | 45.36% | 2.05% | 0.0084 | 0.8048 | 12.5150% | 0.783 | 0.318 | 5.2 |
| FedTree | 99.63% | 62.69% | 33.87% | 25.55% | 27.79% | 0.3120 | 0.9640 | 0.1568% | 11.098 | 7.282 | 91.7 |

### Department non-IID

| Method | Accuracy | Balanced acc. | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR | Train s | Payload MB | Model kB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | 99.74% | 67.38% | 59.44% | 34.84% | 43.93% | 0.5610 | 0.9820 | 0.0692% | 5.327 | 0.000 | 45.6 |
| MLP | 96.92% | 82.66% | 6.23% | 68.31% | 11.40% | 0.0554 | 0.9409 | 2.9950% | 0.632 | 0.000 | 7.0 |
| FedAvg | 96.37% | 72.98% | 4.29% | 49.45% | 7.51% | 0.0330 | 0.9244 | 3.4939% | 0.704 | 0.517 | 7.0 |
| FedProx | 96.84% | 66.68% | 4.82% | 36.34% | 7.63% | 0.0349 | 0.9017 | 2.9798% | 1.002 | 0.517 | 7.0 |
| FedXgbBagging | 99.24% | 57.60% | 35.70% | 15.71% | 16.29% | 0.1205 | 0.9339 | 0.5120% | 1.306 | 0.696 | 38.7 |
| FedXgbCyclic | 99.76% | 68.69% | 67.29% | 37.43% | 46.22% | 0.3898 | 0.9702 | 0.0561% | 1.196 | 1.659 | 40.9 |
| FedYogi | 93.20% | 82.15% | 3.47% | 71.04% | 6.57% | 0.0316 | 0.9104 | 6.7371% | 0.717 | 0.517 | 7.0 |
| FedNova | 95.89% | 72.94% | 3.55% | 49.86% | 6.52% | 0.0301 | 0.9188 | 3.9796% | 0.755 | 0.517 | 7.0 |
| Autoencoder | 89.03% | 63.31% | 1.00% | 37.43% | 1.94% | 0.0078 | 0.7906 | 10.8178% | 0.914 | 0.318 | 5.2 |
| FedTree | 99.69% | 59.18% | 44.64% | 18.44% | 25.35% | 0.2405 | 0.9509 | 0.0740% | 10.094 | 7.282 | 91.7 |

[Per-seed data](../../docs/daily/runs.csv) · [Means, sample SDs and scenario recall](../../docs/daily/analysis/all-methods.csv) · [Original analysis and curves](../../docs/daily/analysis/README.md)

## 2. FedXgbBagging versus FedXgbCyclic

Use these ten matched partitions and the 120-tree budget for the direct comparison. Bagging adds five trees per round in parallel. Cyclic adds one tree per sequential step.

| Control | Rounds or steps | Accuracy | Balanced acc. | Precision | Recall | F1 | Fit and aggregation s |
|---|---:|---:|---:|---:|---:|---:|---:|
| FedXgbCyclic | 120 | 99.776% | 91.96% | 69.06% | 84.10% | 75.12% | 2.535 |
| FedXgbBagging | 24 | 99.918% | 94.81% | 84.93% | 89.67% | 86.75% | 1.508 |

Bagging trained faster on every matched seed. The paired balanced-accuracy difference was +2.85 points with a 95% interval of −2.56 to +8.26. The earlier benchmark ranked the methods differently and used other operating points and training settings.

**Primary detector.** The 900-tree Bagging blend achieved **98.72% balanced accuracy, 86.01% precision, 97.50% recall and 91.07% F1**. It uses a different set of ten seeds, richer features and a frozen validation F2 cutoff. Its scores describe the deployed configuration under this protocol. The earlier 90-tree model remains the efficiency reference.

[Matched seed data](../../docs/paper/models.csv) · [Paired intervals](../../docs/paper/summary.csv) · [Optimization](https://github.com/jaitak2121-spec/FLMAIDS/tree/68ea19f82dcfa7086d27e62a27036cf722ca1c10/results/04_model_optimization/README.md) · [Blend detection](../../docs/security/target_test.csv)

## 3. Static hybrid PQ-TLS versus risk-adaptive hybrid PQAC

Both approaches ran the frozen 900-tree blend on its original ten seeds. Department TLS is identical within each connection schedule. Their employee key policies were compared in a separate replay.

| Condition | A training seconds | B training seconds | Traffic per fit |
|---|---:|---:|---:|
| Persistent | 13.69 | 13.44 | 139.83 MB |
| Verified PSK reconnect | 13.20 | 13.35 | 152.49 MB |

All 40 runs preserved predictions and verified 17,400 resumptions. Both A/B paired training time intervals include zero. Employee requests averaged 4.75 µs for A and 4.84 µs for B, with identical actions. Recommend persistent hybrid TLS, verified resumption on reconnect and fixed employee session keys with adaptive access.

![Detection, delivery and employee replay](../../docs/blend/comparison.png)

[Matched security report](../../docs/blend/README.md) · [Transport CSV](../../docs/blend/transport.csv) · [Employee CSV](../../docs/blend/access.csv) · [Uncertainty](../../docs/blend/summary.csv)

The studies reuse a previously examined CERT cohort. The timing work uses a shared host and loopback, and employee access is simulated. Ten seeds vary partitions of the same days. Different studies use their own selection protocols and report separate evidence.
