# 10 · Reading the statistical evidence

## Primary study intervals

The ten-seed balanced-accuracy interval is 97.96–99.49%. The persistent A/B time difference interval spans zero. Estimates below describe the earlier 90-tree study. [Primary study and data](../../docs/blend/README.md)

## Earlier study

[Dashboard](../README.md) · [630 estimates and contrasts](../../docs/paper/summary.csv) · [Inference implementation](../../src/paper/stats.py) · [Ten matched model outcomes](../../docs/paper/models.csv) · [Transport rows](../../docs/paper/transport.csv) · [Enforcement rows](../../docs/paper/access.csv)

For each metric the summary provides n, mean, sample SD, median, empirical p95 and a two-sided Student 95% interval for the mean. Subtraction always uses the same seed on both sides. Detection rates in CSVs are fractions. Multiply by 100 to express percentage points. Each arm has one timing per seed. A seed's protection replay has 84,029 requests. Its request percentile is a different quantity from the across-seed percentile.

| Within-seed difference | Mean | 95% interval |
|---|---:|---:|
| Bagging 120 − Cyclic 120, time | −1.027 s | [−1.121, −.933] |
| Bagging 120 − Cyclic 120, balanced accuracy | +2.85 pp | [−2.56, +8.26] |
| Bagging 90 − Bagging 120, time | −.787 s | [−.841, −.734] |
| Bagging 90 − Bagging 120, balanced accuracy | −.20 pp | [−1.85, +1.45] |
| Bagging 90 − Bagging 120, F1 | +.16 pp | [−2.07, +2.39] |
| E6 − E5, access latency | +.038 µs | [−.215, +.292] |

The 13 paired tests use exact sign flips under a symmetric difference assumption and Bonferroni adjustment. The two Bagging timing improvements above each had adjusted p=.0254. The balanced accuracy differences had adjusted p=1. Confidence intervals describe uncertainty across the ten assignments of the same test data. Neither repeated dates nor the repeated pooled predictions are independent test populations.

[Prior ten-seed validation](../../docs/final/final_model_comparison.csv) · [Previous security statistics](../../docs/final/final_security_comparison.csv) · [Earlier validation statistics](../../docs/validation/STATS.md) · [Study crosswalk](../historical/README.md)
