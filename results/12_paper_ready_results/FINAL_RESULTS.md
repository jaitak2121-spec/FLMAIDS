# FLMAIDS · Final experimental evidence

**[Print the primary 900-tree results](../../docs/blend/FLMAIDS_primary_results.pdf)**

## Primary detector · 900-tree blend

**98.72% balanced accuracy, 86.01% precision, 97.50% recall and 91.07% F1.** Across both security approaches, all 40 training runs on the original ten seeds preserved the locked predictions. Persistent A/B training averaged 13.69/13.44 s with 139.83 MB. Both paired timing intervals include zero. Use persistent hybrid TLS, verified PSK on reconnect and a separate adaptive employee access gate.

[Matched results and graph](../../docs/blend/README.md) · [LaTeX](../../docs/blend/table.tex) · [Statistics](../../docs/blend/summary.csv)

**[Print the earlier 90-tree comparison](print/FLMAIDS_results.pdf)** · [Preview pages and download tables](print/README.md)

[All research results](../README.md) · [Methods](../../docs/paper/METHODS.md) · [Full report](../../docs/paper/REPORT.md) · [Model table CSV](models.csv) · [Transport table CSV](security.csv) · [LaTeX](../../docs/paper/tables.tex) · [Graphic files](README.md)

**Research question.** Can five departments jointly train an insider detector quickly while protecting update traffic and containing employee false alarms? The earlier efficiency design pairs a parallel 90-tree detector with persistent hybrid TLS and a separate four-tier local gate. The operating point was frozen on validation. The test population contains 244 malicious days among 84,029 observations. The ten matched partitions use the same underlying days.

## Earlier efficiency study · distinct seeds and F1 cutoff

| Approach | Balanced accuracy | Precision | Recall | F1 | Fit seconds | Peak process MB | Model kB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Central 120 | 98.15% | 96.71% | 96.31% | 96.51% | 1.707 | 1,005 | 165 |
| Cyclic 120 | 91.96% | 69.06% | 84.10% | 75.12% | 2.535 | 1,015 | 153 |
| Bagging 120 | **94.81%** | 84.93% | 89.67% | 86.75% | 1.508 | 1,023 | 195 |
| Efficiency reference Bagging 90 | 94.61% | **85.24%** | 89.26% | **86.91%** | **.720** | 1,029 | 146 |

Bold indicates the best federated mean for that column. The selected model used 18 parallel rounds and 48 features. Batch inference took 45.70 ms. Each fit produced 9.02 MB of serialized exchange during the in-memory study. Its average balanced accuracy was 94.61% with 95% seed interval 93.08–96.14%. The 120-tree detector averaged 94.81%. The smaller configuration saved time and storage with slightly lower balanced accuracy and slightly higher memory. The 900-tree primary results appear above.

![Quality and training time](../02_centralized_and_federated_models/time_quality.png)

## Earlier 90-tree secure delivery

| Condition | Complete fit ± SD | Bytes on loopback | Employee replay µs |
|---|---:|---:|---:|
| A2 · persistent, fixed employee session key | .700 ± .086 s | 10.185 MB | 4.856 |
| B1 · persistent, tier-specific derivation | .696 ± .083 s | 10.185 MB | 4.894 |
| A3 · verified resumption, fixed employee session key | .724 ± .090 s | 11.435 MB | 4.856 |
| B2 · verified resumption, tier-specific derivation | .719 ± .070 s | 11.435 MB | 4.894 |

The FL training and access columns describe separate clocks. Employee replay is shared across both schedules. Across 80 independent fits all checkpoint and prediction checks passed. In the reconnect arms 1,700 resumptions succeeded. Verified resumption shortened the handshake by about 85%. Complete fits used about 5% less time than fresh connections each round. The paired timing evidence leaves both A and B plausible speed winners. Department risk never changes the authentication mode.

Both gates denied a mean of 217.8 malicious days and 40.6 benign days. They challenged a mean of 47.6 benign requests. Adaptive key derivation left every decision unchanged. Prefer persistent mutual hybrid TLS, ticket resumption for reconnects and fixed session encryption with adaptive employee decisions. Tier-specific key derivation is optional where required for key separation.

## Context for the earlier 90-tree study

The contribution is a matched study of parallel federated training, verified hybrid delivery and employee policy replay. The ordinary accuracy of 99.921% must be read alongside a 99.710% all-benign reference. A previous study already examined these dates. The 97% balanced accuracy and 90% F1 targets remain open for the efficient model. The [published MAIDS task](../08_maids_vs_flmaids/README.md) differs in unit, labels and distribution. The evidence supports a local efficiency trade-off. It leaves the relative ranking against MAIDS unresolved.

[Contribution statement](CONTRIBUTIONS.md) · [Limitations](LIMITATIONS.md) · [Professor briefing](MEETING.md) · [Paired statistics](../../docs/paper/summary.csv) · [Run instructions](../../docs/paper/METHODS.md)
