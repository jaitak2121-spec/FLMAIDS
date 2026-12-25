# 03 · Serial versus parallel training

[Dashboard](../README.md) · [Study section 3](../../docs/paper/REPORT.md#3-fedxgbcyclic-and-fedxgbbagging) · [Matched outcomes](../../docs/paper/models.csv) · [Paired statistics](../../docs/paper/summary.csv) · [Per-client exposures](../../docs/paper/clients.csv)

Both controls use 120 histogram trees, depth five, positive weight five, five clients and the same 48 features. Each makes 24 passes over all client rows in total. Cyclic visits one site at a time for 120 steps. Bagging fits five trees simultaneously against the same model for each of 24 rounds. Their per-tree rates are .4 and .08 respectively.

| Bagging 120 minus Cyclic 120 | Average difference | 95% paired interval |
|---|---:|---:|
| Fit time | −1.027 s | −1.121 to −.933 s |
| Balanced accuracy | +2.85 pp | −2.56 to +8.26 pp |
| F1 | +11.63 pp | −3.83 to +27.09 pp |

![Validation learning by total trained trees](../../docs/paper/learning.png)

Bagging fit faster in 10/10 pairs. Cyclic had a 153 kB checkpoint versus 195 kB and processed the batch in 51.96 versus 60.11 ms. Seed 239 lost most of its validation ranking ability during sequential fitting. We retained it. Lowering Cyclic's rate to .08 increased mean validation F1 from .787 to .852 in a separate diagnostic. The original matched controls establish the case for parallel execution. The magnitude of the quality difference depends on partition and settings.

[Learning CSV](../../docs/paper/learning.csv) · [Cyclic sensitivity CSV](../../docs/paper/cyclic_sensitivity.csv) · [Baseline validation CSV](../../docs/paper/validation.csv) · [Learning PDF](../../docs/paper/learning.pdf) · [Previous Cyclic analysis](../../docs/daily/analysis/README.md)
