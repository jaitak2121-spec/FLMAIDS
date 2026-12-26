# 02 · Detection evidence

## Primary detection

The blend achieved 98.72% balanced accuracy and 91.07% F1. The table and curves below describe the separate single-ensemble study. [Primary study and data](../../docs/blend/README.md)

## Earlier study

[Dashboard](../README.md) · [Seed scores](../../docs/paper/models.csv) · [Mean metrics](../12_paper_ready_results/models.csv) · [Intervals](../../docs/paper/summary.csv) · [All paired formats](../12_paper_ready_results/README.md)

**Paper comparison.** Ten matched client assignments. All rows with window `full` use the same 244 positive and 83,785 benign days in 2011. The February-onward slice overlaps the full evaluation. Central means centralized XGBoost, Cyclic and Bagging use 120 trees, and Selected is the optimized 90-tree model. The pooled reference is deterministic for these settings.

![Confusion counts](../../docs/paper/confusion.png)

![Precision versus recall](pr.png)

![ROC at full and low false alarm rates](roc.png)

[PR PDF](pr.pdf) · [ROC PDF](roc.pdf) · [Display grid CSV](curves.csv) · [Confusion PDF](../../docs/paper/confusion.pdf) · [Detection PDF](../../docs/paper/detection.pdf)

The two new curves use the original locked risk scores. All 40 checkpoint replays reproduced published TP, TN, FP, FN, balanced accuracy, trapezoidal PR-AUC, average precision and ROC-AUC. At a repeated x-coordinate the plotted curve keeps the last point and interpolates along the next segment. The published AUCs use the original unsmoothed grid of thresholds. The CSV includes 1,001 x-values per curve and model, the seed mean, sample SD and count. It contains no employee scores. With the authorized checkpoints and feature cache after replay, use `python -m scripts.result_curves`. Run `python -m scripts.result_tables` to render the public data.

## Historical controls · three seeds

The earlier aligned study used EWMA .25 with a validation F1 operating point. Values below are percentages. Its calibrated decision and training budget differ from the current lock.

| Earlier method | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| XGBoost | 96.72 | 99.56 | 93.44 | 96.41 |
| MLP | 82.03 | 29.86 | 64.62 | 38.83 |
| FedAvg | 81.63 | 5.21 | 66.94 | 9.60 |
| FedProx | 76.14 | 4.49 | 55.87 | 8.20 |
| FedNova | 79.59 | 4.88 | 63.11 | 8.88 |
| FedAdam | 80.10 | 1.45 | 60.69 | 2.76 |
| FedYogi | 76.94 | 2.79 | 62.02 | 5.11 |
| Autoencoder | 50.08 | 0.64 | 0.41 | 0.46 |
| FedTree | 76.91 | 91.93 | 53.83 | 67.83 |
| Cyclic | 97.30 | 81.94 | 94.67 | 87.09 |
| Bagging | 93.98 | 90.84 | 87.98 | 89.20 |

[Three-seed source](../../docs/team/models.csv) · [Score and rule definitions](../../docs/team/MODELS.md) · [Ten-method benchmark](../../docs/daily/analysis/README.md) · [Historical PR PDF](../../docs/validation/figures/pr.pdf) · [Historical ROC PDF](../../docs/validation/figures/roc.pdf)

## Detection review

[Per-seed account totals](accounts.csv) · [Four comparison panels](../12_paper_ready_results/print/scenarios.png)
