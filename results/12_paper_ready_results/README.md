# 12 · Publication package

**[Print the primary 900-tree results](../../docs/blend/FLMAIDS_primary_results.pdf)**

**[Primary 900-tree paper results and matched security figure](../../docs/blend/README.md)** · [Vector PDF](../../docs/blend/comparison.pdf) · [LaTeX table](../../docs/blend/table.tex)

The package below preserves the 90-tree efficiency study.

[Dashboard](../README.md) · **[FINAL_RESULTS.md](FINAL_RESULTS.md)** · [Reproduce the dashboard](REPRODUCE.md) · [Contribution summary](CONTRIBUTIONS.md) · [Limitations](LIMITATIONS.md) · [Professor meeting notes](MEETING.md)

**[Print the earlier 90-tree booklet](print/FLMAIDS_results.pdf)** · [Separate charts, PDFs and CSV tables](print/README.md) · [Rebuild the publication package](REPRODUCE.md)

![Matched detection summary](print/detection.png)

The 22 individual plot pairs below are complemented by five printable spreads with charts and editable source tables. Use the spreads for review and the standalone vectors for manuscript placement.

## Tables for a six-page paper

| Table | Column-ready source | Measurements | Uncertainty |
|---|---|---|---|
| Model comparison | [Means CSV](models.csv) | [40 fits and time slice](../../docs/paper/models.csv) | [Matched contrasts](../../docs/paper/summary.csv) |
| Security comparison | [Means CSV](security.csv) | [80 runs](../../docs/paper/transport.csv) · [30 replays](../../docs/paper/access.csv) | [Timing and access estimates](../../docs/paper/summary.csv) |
| Primitives | [Operations](../05_cryptographic_benchmarks/operation_us.csv) | [1,200 samples](../../docs/paper/components.csv) | [Per-component estimates](../../docs/paper/summary.csv) |
| Original paper | [Study comparison](../08_maids_vs_flmaids/README.md) | [Publication](https://doi.org/10.1007/s10586-023-04263-9) | Different task |

Use [tables.tex](../../docs/paper/tables.tex) inside a wide table float. The three fragments cover the primary models, all transport arms and local employee replay. The two new mean CSVs retain fractions for rates, bytes for size, ms for batch prediction, µs for employee requests and seconds for fits. Resumption entries are empty when a schedule never resumed. Scores on the static transport and adaptive transport share one model. Employee outcomes are linked by policy and repeated across schedules for lookup only.

## Figure gallery

Each row pairs a review image with a vector file and the measurements behind it. The current models and security arms have n=10 per condition. Validation plots identify their own sample sizes. The plots use seed SD for variability. The paper confidence intervals come from the [statistical table](../../docs/paper/summary.csv).

| Plot | PNG | PDF | Measurements |
|---|---|---|---|
| Ordinary accuracy | [PNG](../../docs/paper/accuracy.png) | [PDF](../../docs/paper/accuracy.pdf) | [Data](../../docs/paper/models.csv) |
| Balanced accuracy | [PNG](../../docs/paper/balanced.png) | [PDF](../../docs/paper/balanced.pdf) | [Data](../../docs/paper/models.csv) |
| Precision, recall and F1 | [PNG](../../docs/paper/detection.png) | [PDF](../../docs/paper/detection.pdf) | [Data](../../docs/paper/models.csv) |
| Confusion matrices | [PNG](../../docs/paper/confusion.png) | [PDF](../../docs/paper/confusion.pdf) | [Data](../../docs/paper/models.csv) |
| Raw validation average precision | [PNG](../../docs/paper/learning.png) | [PDF](../../docs/paper/learning.pdf) | [Data](../../docs/paper/learning.csv) |
| Fit and aggregation | [PNG](../../docs/paper/seconds.png) | [PDF](../../docs/paper/seconds.pdf) | [Data](../../docs/paper/models.csv) |
| Batch inference | [PNG](../../docs/paper/infer_ms.png) | [PDF](../../docs/paper/infer_ms.pdf) | [Data](../../docs/paper/models.csv) |
| Validation frontier | [PNG](../../docs/paper/pareto.png) | [PDF](../../docs/paper/pareto.pdf) | [Data](../../docs/paper/frontier.csv) |
| Budget and validation performance | [PNG](../../docs/paper/trees.png) | [PDF](../../docs/paper/trees.pdf) | [Data](../../docs/paper/screen.csv) |
| Feature count and time | [PNG](../../docs/paper/features.png) | [PDF](../../docs/paper/features.pdf) | [Data](../../docs/paper/screen.csv) |
| Checkpoint storage | [PNG](../../docs/paper/model_bytes.png) | [PDF](../../docs/paper/model_bytes.pdf) | [Data](../../docs/paper/models.csv) |
| Training process peak memory | [PNG](../../docs/paper/rss_mb.png) | [PDF](../../docs/paper/rss_mb.pdf) | [Data](../../docs/paper/models.csv) |
| Eight security conditions | [PNG](../../docs/paper/security.png) | [PDF](../../docs/paper/security.pdf) | [Data](../../docs/paper/transport.csv) |
| Handshake latency | [PNG](../../docs/paper/handshake.png) | [PDF](../../docs/paper/handshake.pdf) | [Data](../../docs/paper/transport.csv) |
| Communication overhead | [PNG](../../docs/paper/traffic.png) | [PDF](../../docs/paper/traffic.pdf) | [Data](../../docs/paper/transport.csv) |
| Secure delivery memory | [PNG](../../docs/paper/secure_memory.png) | [PDF](../../docs/paper/secure_memory.pdf) | [Data](../../docs/paper/transport.csv) |
| Access-control effectiveness | [PNG](../../docs/paper/access.png) | [PDF](../../docs/paper/access.pdf) | [Data](../../docs/paper/access.csv) |
| Proposed architecture | [PNG](../../docs/paper/architecture.png) | [PDF](../../docs/paper/architecture.pdf) | [Data](../../docs/paper/lock.json) |
| Precision–recall and high-recall detail | [PNG](../02_centralized_and_federated_models/pr.png) | [PDF](../02_centralized_and_federated_models/pr.pdf) | [Data](../02_centralized_and_federated_models/curves.csv) |
| ROC and low-FPR detail | [PNG](../02_centralized_and_federated_models/roc.png) | [PDF](../02_centralized_and_federated_models/roc.pdf) | [Data](../02_centralized_and_federated_models/curves.csv) |
| Training cost and balanced accuracy | [PNG](../02_centralized_and_federated_models/time_quality.png) | [PDF](../02_centralized_and_federated_models/time_quality.pdf) | [Data](../../docs/paper/models.csv) |
| Component cryptography | [PNG](../05_cryptographic_benchmarks/algorithms.png) | [PDF](../05_cryptographic_benchmarks/algorithms.pdf) | [Data](../05_cryptographic_benchmarks/operation_us.csv) |

For a short presentation use the architecture, confusion counts, quality–time plot, communication and employee outcomes. [Reproduction](../../docs/paper/METHODS.md) explains data access, timing and aggregation. The [earlier paper brief](../../FINAL_COMPARISON.md) preserves the prior study.
