# 08 · What we can compare with MAIDS

[Dashboard](../README.md) · [Study comparison](../../docs/paper/REPORT.md#7-comparison-with-published-maids) · [Original publication](https://doi.org/10.1007/s10586-023-04263-9) · [Earlier methodology review](../../docs/validation/MAIDS.md) · [Measured controls](../../docs/paper/models.csv)

The published MAIDS task inspired the pooled XGBoost control. The following table keeps the paper’s reported averages intact. Balanced accuracy is available for the present task only.

| Evidence | Accuracy | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Gupta et al., abstract and Table 4 | 95.55% | — | 95.30% | 95.50% | 95.20% |
| FLMAIDS pooled control, 120 trees | 99.980% | 98.15% | 96.71% | 96.31% | 96.51% |
| FLMAIDS primary blend, 900 trees | 99.94% | 98.72% | 86.01% | 97.50% | 91.07% |
| FLMAIDS efficiency reference, 90 trees | 99.921% | 94.61% | 85.24% | 89.26% | 86.91% |

The published PDF gives 95.30% recall in Table 3. Its abstract and Table 4 give 95.50%. These are author-reported results from 10,000 agents in an extended scenario with different categories and unknown base rates. The present evaluation covers one decision per active account-day. We lack the extended records and identical split required for replication. Our pooled reference uses the daily predictors and chronological cutoff that the federated arms use.

MAIDS describes an agent eligibility mechanism and centralized XGBoost. FLMAIDS preserves local training records, applies a causal score and measures secure update exchange. The supplied MAIDS study offers no matched hybrid TLS timing. Published accuracy, balanced accuracy and the computational costs answer separate questions. Our federated precision, recall and F1 were numerically lower than the paper’s reported values. We cannot infer an experimental ranking across the two tasks.

The primary blend's recall was numerically higher than the reported MAIDS result, while precision and F1 were lower. Population and prediction unit prevent a matched superiority claim. [Blend evidence](../../docs/blend/README.md)
