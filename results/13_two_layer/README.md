# FLMAIDS · Detection and two-layer security

[Tables with sample SDs](summary.csv) · [Synthetic schemas and reproduction](../../synthetic/README.md) · [Vector figure](workflows.pdf)

Sections 1–3 use CERT r4.2. Sections 4–7 distinguish the original secured training measurements from supplemental workload replays. The original ten-method benchmark uses three seeds. New workload means use ten runs on one schedule per configuration, with identical inputs within each seed. The same 2011 cohort has been examined previously.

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

[120-tree seed records](../../docs/paper/models.csv)

## 3. Accuracy and efficiency models

| FedXgbBagging | Balanced accuracy ± SD | Precision | Recall | F1 | PR-AUC | Batch ms | UBJ kB |
|---|---:|---:|---:|---:|---:|---:|---:|
| 900 trees | 98.72% ± 1.07 pp | 86.01% | 97.50% | 91.07% | 0.9880 | 460.22 | 1267.2 |
| 90 trees | 94.61% ± 2.14 pp | 85.24% | 89.26% | 86.91% | 0.9479 | 45.64 | 145.6 |

[Checkpoint replay](inference.csv) uses the median of five warm single-thread predictions per run on 84,029 active days, including ensemble averaging. Feature preparation and EWMA are excluded. Seeds and features differ between model families. The 90-tree efficiency reference took 0.720 s to fit and aggregate with 1028.5 MB RSS in its original study. The secured 900-tree timings below include delivery, so the two fit times have different scopes.

The primary result uses the original validation F2 thresholds. The [99.10% alternative](../../docs/blend/BALANCED.md) is retrospective and excluded from both model rows and synthetic decisions. Training ended in October 2010. Validation covered November–December. There were 244 malicious test days.

## 4. Full hybrid TLS versus verified PSK

A and C reconnect on every exchange of the same serialized updates. The table uses synthetic L2 schedules with real TLS. Exchange includes the scheduled read hold. Full and resumed columns measure handshakes only.

| Mode | Full per run | Resumed per run | Full ms | Resumed ms | Exchange ms | Traffic MB |
|---|---:|---:|---:|---:|---:|---:|
| A · fresh, no tickets | 900 | 0 | 2.162 | — | 3.954 | 130.64 |
| C · verified PSK | 60 | 840 | 2.429 | 0.634 | 2.441 | 116.50 |

C saved 14.14 MB per replay. Every component start and simulated expiry required fresh authentication. No model bytes were sent as early data.

## 5. Static versus risk-adaptive hybrid security

Original [900-tree training runs](../../docs/blend/transport.csv), without the synthetic expiry schedule. Compare only within each connection mode. The employee policy runs outside the FL timer. D uses the existing adaptive employee keys and the same department transport as its static counterpart.

| Mode | Employee keys | Fit + delivery s ± SD | Peak RSS MB | TLS MB |
|---|---|---:|---:|---:|
| Persistent | Fixed | 13.69 ± 1.49 | 2572.0 | 139.83 |
| Persistent | Adaptive | 13.44 ± 0.84 | 2586.6 | 139.83 |
| Reconnect PSK | Fixed | 13.20 ± 0.76 | 2552.7 | 152.49 |
| Reconnect PSK | Adaptive | 13.35 ± 0.88 | 2535.3 | 152.49 |

[Paired intervals](../../docs/blend/summary.csv) include zero for both timing differences. All 40 fits preserved predictions. The security policy confers no demonstrated detection improvement.

## 6. Synthetic L1 employee requests

[Request results](l1.csv) per 84,029 synthetic requests, including 68,594 authorized and 1,726 independently simulated misuse attempts. False denials include failed challenges on authorized requests. Unnecessary challenges count prompts on authorized requests. Mean and p95 are averages of per-run latency statistics in microseconds.

| Rule | Keys | False denials | Misuse blocked | Unauthorized grants | Unnecessary challenges | Mean µs | p95 µs |
|---|---|---:|---:|---:|---:|---:|---:|
| lenient | adaptive | 202.4 | 273.9 | 1452.1 | 34.1 | 5.15 | 8.01 |
| lenient | fixed | 202.4 | 273.9 | 1452.1 | 34.1 | 5.21 | 8.12 |
| strict | adaptive | 219.8 | 275.2 | 1450.8 | 61.9 | 5.26 | 8.20 |
| strict | fixed | 219.8 | 275.2 | 1450.8 | 61.9 | 5.08 | 7.95 |

All authentication and permission failures were blocked. Most simulated misuse passed because it can use valid credentials and was generated independently of prior behavior. Strict thresholds blocked only 1.3 additional attempts on average while adding 17.4 false denials. This workload favors lenient thresholds for lower disruption. MFA and administrator actions were simulated. These rates do not estimate malicious-day recall.

## 7. Synthetic L2 communication

[Transport results](l2.csv) for five trusted clients, six components, 180 rounds, 900 verified exchanges and 30 scheduled expiries per run. B reuses open connections. D repeats the matching transport with no employee risk input. All arms use identical payload bytes by seed. Overhead includes framing and TLS above serialized payload, excluding TCP/IP. The read hold simulates delayed application consumption on loopback. Timing varies on a shared host.

| Arm | Full | Resumed | Reused open | Framing + TLS MB | Mean ms | No hold ms | 1 ms hold ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 900 | 0 | 0 | 28.72 | 3.954 | 3.357 | 4.552 | 5.867 |
| B | 60 | 0 | 840 | 2.17 | 1.130 | 0.544 | 1.718 | 3.609 |
| C | 60 | 840 | 0 | 14.57 | 2.441 | 1.852 | 3.031 | 3.933 |
| D-persistent | 60 | 0 | 840 | 2.17 | 1.108 | 0.524 | 1.694 | 3.512 |
| D-resume | 60 | 840 | 0 | 14.57 | 2.686 | 2.109 | 3.264 | 4.352 |

### Matched security comparison

Static and adaptive refer to employee key handling. Both enforce the same risk tiers. Static uses session keys and adaptive derives keys for monitor and step-up. L2 compares replicate runs of identical transport code under each schedule. No employee risk enters TLS. The earlier training arm names are separate from these workload codes.

| Condition | Static | Adaptive | Adaptive − static, 95% interval |
|---|---:|---:|---:|
| L1 request µs, lenient | 5.214 | 5.147 | -0.067 [-0.300, +0.165] |
| L1 request µs, strict | 5.080 | 5.256 | +0.176 [+0.003, +0.350] |
| L2 exchange ms, persistent | 1.130 | 1.108 | -0.022 [-0.082, +0.037] |
| L2 overhead MB, persistent | 2.165 | 2.165 | +0.000 [+0.000, +0.000] |
| L2 exchange ms, reconnect | 2.441 | 2.686 | +0.245 [-0.164, +0.654] |
| L2 overhead MB, reconnect | 14.573 | 14.573 | +0.000 [+0.000, +0.000] |

[All paired outcomes](paired.csv) use unadjusted paired t intervals across ten seeds on a shared host. The small strict-policy latency increase is exploratory. The other mean latency intervals include zero. Employee decisions matched exactly and each matched L2 pair had equal communication volume. This does not establish equivalent protection against attacks. No hostile clients were simulated.

![Access and transport comparisons](workflows.png)

## 8. Complete FLMAIDS architecture

1. Five departments train parallel local trees. The trusted server aggregates updates and returns the global model. Keep authenticated links open and use verified resumption after reconnects when valid.
2. L2 uses [mutual TLS 1.3](../../scripts/secure_tls.c) with X25519 + ML-KEM-768, ML-DSA-65 certificates and AES-256-GCM. The harness checks peer identity, group, cipher and resumption before transferring model data. Invalid sessions fail closed. Scheduled expiry starts a fresh context.
3. L1 uses the previous completed day’s blend score and per-employee EWMA. Authentication and permissions gate access before allow, monitor, step-up or deny and revoke. No employee score changes department encryption.
4. These are complementary laboratory replays. Measure end-to-end latency with real identity services and production networks before deployment. The [original contributor implementations](../../README.md) and historical studies remain available.
