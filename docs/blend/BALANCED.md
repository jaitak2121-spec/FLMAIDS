# Balanced accuracy on CERT r4.2

The primary 900-tree FedXgbBagging blend achieved **98.72% mean balanced accuracy** across ten department assignments. Nine exceeded 97%. Seed 107 scored 96.31%. The original validation F2 thresholds remain fixed.

| Model and validation rule | Balanced accuracy ± SD | Recall | Precision | F1 | Test false-positive rate | Mean false alarms | Mean misses |
|---|---:|---:|---:|---:|---:|---:|---:|
| Blend, original F2 | 98.72 ± 1.07% | 97.50% | 86.01% | 91.07% | 0.0506% | 42.4 | 6.1 |
| Blend, 0.05% cap | 99.10 ± 0.66% | 98.24% | 86.28% | 91.81% | 0.0463% | 38.8 | 4.3 |
| Pooled XGBoost, 0.05% cap | 98.15 ± 0.00% | 96.31% | 96.71% | 96.51% | 0.0095% | 8.0 | 9.0 |

Under the common validation cap, the blend gained 0.95 percentage points of balanced accuracy and missed 4.7 fewer malicious days on average. It raised 30.8 more false alarms and lost 4.70 points of F1. All ten blend runs exceeded 97% balanced accuracy under this secondary rule. Four exceeded the validation cap on test, reaching up to 0.0776%. The cap does not guarantee a deployment alarm rate.

## Interpretation and reproduction

- The same 84,029 active user-days in 2011 include 244 malicious and 83,785 benign days. Always predicting benign gives 99.71% ordinary accuracy and 50% balanced accuracy. Balanced accuracy averages sensitivity and specificity. The test distribution is unchanged.
- Training ends in October 2010. November and December validation scores determine the raw F1 cutoff and the final decision threshold after causal per-user EWMA (α = 0.75). State restarts at each evaluation window. The secondary rule maximizes validation recall at FPR ≤ 0.05%, breaking ties by highest threshold.
- Values are means and sample SDs across runs on one previously examined test window. This retrospective comparison needs confirmation on fresh data. The pooled model uses 48 features and 120 trees. The blend uses six ensembles with additional history and metadata. Training seeds differ and all ten pooled checkpoints give identical predictions. These differences prevent attributing the gain solely to federation.
- The [published MAIDS study](../validation/MAIDS.md) reports ordinary accuracy on a different task. Its 95.55% cannot establish a balanced accuracy improvement here.
- Run `python -m scripts.verify_balanced` from the repository root with the local processed CERT frame, metadata and saved validation, security and paper checkpoints. The replay checks the locked metrics and writes [aggregate results by seed](balanced_audit.csv). The [original results](../security/target_test.csv) and [security comparison](README.md) remain unchanged.
