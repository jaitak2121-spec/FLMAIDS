# FLMAIDS · Earlier 90-tree printable comparison

[**Download all five pages as a single PDF**](FLMAIDS_results.pdf) · [Paper brief](../FINAL_RESULTS.md) · [All source measurements](../../historical/INDEX.md)

For the primary detection model, use the [900-tree results booklet](../../../docs/blend/FLMAIDS_primary_results.pdf).

Print on A4 landscape, one page per sheet. All pages use the chronological FLMAIDS lock and ten matched client partitions. In the graphs, orange means Cyclic 120, blue means Bagging 120 and green means Bagging 90. The employee page uses a color for each action. Security bars pair schedules by approach.

| Page | PNG at 320 DPI | Vector PDF | Editable table | Source data |
|---|---|---|---|---|
| 1 · Detection and insider coverage | [Image](detection.png) | [PDF](detection.pdf) | [Table 1](table1.csv) | [Days](../../../docs/paper/models.csv) · [Accounts](../../02_centralized_and_federated_models/accounts.csv) |
| 2 · PR, ROC, validation and scenario recall | [Image](scenarios.png) | [PDF](scenarios.pdf) | [Scenarios](scenario_recall.csv) | [Curves](../../02_centralized_and_federated_models/curves.csv) · [Validation AP](../../../docs/paper/learning.csv) |
| 3 · Fit, inference, memory and exchange | [Image](costs.png) | [PDF](costs.pdf) | [Table 2](table2.csv) | [Model rows](../../../docs/paper/models.csv) |
| 4 · Four employee tiers and latency | [Image](employee.png) | [PDF](employee.pdf) | [Table 3](table3.csv) | [Tiers](../../07_ewma_and_access_control/tiers.csv) · [Policies](../../../docs/paper/access.csv) |
| 5 · Secure delivery and PSK | [Image](transport.png) | [PDF](transport.pdf) | [Table 4](table4.csv) | [Training records](../../../docs/paper/transport.csv) |

## Reading the tables

* **Table 1.** Hit means a unique malicious account flagged on at least one correctly labeled malicious day. The denominator is 18 accounts. Mean counts can be fractional across the ten assignments. The 90-tree detector covered 17.2 of 18 accounts, 217.8 of 244 malicious days and 85.24% precision. Detection on one day can coexist with missed days for the same employee.
* **Scenarios.** S1–S3 are the official scenario numbers in the account-day answer map. Their denominators are 16, 226 and two positive days. Both ROC and PR plots use per-seed scores on the frozen test window. The learning curves use validation AP. The pooled reference appears in the table. The colored plots focus on the three federated candidates.
* **Table 2.** Fit is in-memory time. Exchange is serialized model payload. The pooled row has zero FL rounds. All sizes are decimal. RAM includes the evaluation process. Reference labels indicate total trees.
* **Table 3.** Denied counts refer to malicious days. Benign MFA counts simulated prompts. The static allow-all control shows cost with the gate bypassed. E5 holds a session key fixed and adapts access. E6 adapts key derivation as well. Monitoring is the second tier and approval is the third.
* **Table 4.** S0 is plaintext, S1 classical TLS and S2 pure lattice TLS. A1 opens a fresh hybrid connection every round. A2/B1 keep connections open. A3/B2 verify PSK resumption on reconnect. TLS write and read measure CPU around calls at both endpoints. A dash means the condition did not perform the operation. [Latency variance and matched intervals](../../../docs/paper/summary.csv)

## Contributor provenance

The grouped bar comparisons, four-panel detection page and table format draw on Krish’s [four-tier AEE submission](../../../krish/README.md) and [hybrid prototype](../../../hybrid_krish/README.md). Anurag contributed the causal risk and decision workflow. Jai Tak coordinated the matched chronological evaluation. We preserved the corresponding result directories. This edition uses one validation-selected cutoff per model and seed, at the observed prevalence. It omits the retrospective peak test ROC cutoff. The archives contain their own employee counts and protocol labels.

[Detector and client pipeline](../../../src/paper/) · [Table and chart exporter](../../../scripts/result_book.py) · [Aggregate replay](../REPRODUCE.md)
