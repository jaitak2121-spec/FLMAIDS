# 04 · Choosing a tree budget

## Accuracy-first selection

The 900-tree blend is the primary detector. The 90-tree model remains the efficiency reference from the constrained search. [Primary study and data](../../docs/blend/README.md)

## Earlier study

[Dashboard](../README.md) · [Search grid](../../configs/paper.json) · [Screen](../../docs/paper/screen.csv) · [Validation rows](../../docs/paper/validation.csv) · [Frontier](../../docs/paper/frontier.csv) · [Learning curves](../../docs/paper/learning.csv) · [Stopping replay](../../docs/paper/early_stopping.csv)

We screened 20 configurations on two assignments. Ten assignments repeated the reference plus three nonbaseline finalists. The precision floor of 85% and FPR limit of 0.05% apply to validation averages. Candidate 18 achieved the highest eligible average of balanced accuracy and F1. Candidate 16 with F2 achieved 96.63% validation balanced accuracy but precision fell to 70.32%.

![Validation trade-offs](../../docs/paper/pareto.png)

[Feature and timing plot](../../docs/paper/features.pdf) · [Budget plot](../../docs/paper/trees.pdf) · [Frozen configuration](../../docs/paper/lock.json) · [Locked seed comparison](../../docs/paper/models.csv)

**Selected for frequent updates.** The 90-tree model uses 18 five-client rounds, 48 features, depth 5, nominal rate .55 divided by five, class weight 5, L2 1 and minimum child weight 1. Ordered batched aggregation and immutable broadcast buffers contribute to its time saving. Mean peak RSS rose from 1,023 to 1,029 MB. Balanced accuracy went from 94.81% to 94.61%. Choose the 120-tree control when that small measured advantage matters more than speed. The confidence interval includes both gain and loss.

## Earlier budgets and detection targets

| Study | Seeds | Trees | Gate | Balanced accuracy | Precision | F1 |
|---|---:|---:|---|---:|---:|---:|
| Contributor-aligned reference | 3 | 120 | EWMA .25, validation TNR97 | 98.47% | 8.70% | 16.00% |
| Same reference | 3 | 120 | EWMA .25, validation F1 | 93.98% | 90.84% | 89.20% |
| Earlier locked comparison | 10 | 120 | EWMA .75, F1 | 95.55% | 84.41% | 87.14% |
| Accuracy-focused blend | 10 | 900 | EWMA .75, F2 | 98.72% | 86.01% | 91.07% |
| Blend subset | 3 | 900 | Same blend rule | 99.02% | 88.34% | 92.93% |

The blend averages six separate fits totaling 900 trees. Its archived three-seed persistent transport averaged 19.69 s and 135.65 MB. The new 90-tree transport study uses different assignments, one model and a different operating point. Keep the archived timing paired with its own model. The older three-seed validation-only sweep reached 93.29%, 93.61%, 94.14%, 92.87% and 93.71% balanced accuracy at 120, 210, 300, 450 and 600 trees.

[Earlier validation-only CSV](../../docs/final/validation_sweep.csv) · [Sweep graph](../../docs/final/budget.png) · [Three-seed operating points](../../docs/team/models.csv) · [120 and blend subset](../../docs/final/model_seeds.csv) · [Original ten-seed blend](../../docs/security/target_test.csv) · [Transport measurements](../../docs/team/transport.csv) · [Blend composition](../../docs/security/TARGET.md)
