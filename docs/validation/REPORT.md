# FLMAIDS research validation

## Finding

Choose FedXgbBagging for the next **parallel local training** prototype. Pooled XGBoost is the accuracy reference when centralization is permissible. Cyclic is useful where one site at a time can extend a model. The distinction matters because a lower total update count, a faster simulator and a better detector answer different questions.

[Supervisor brief](SUPERVISOR.md) · [Audit](AUDIT.md) · [Matched MAIDS adaptation](MAIDS.md) · [Timings](SPEED.md) · [Statistical checks](STATS.md) · [Agent eligibility](AEE.md) · [Transport](SECURITY.md) · [Prior work](RELATED.md) · [Limitations](LIMITATIONS.md) · [Reproduction](REPRODUCE.md) · [Paper draft](PAPER.md) · [Figure downloads](FIGURES.md)

![Controlled means and sample SD](figures/supervisor.png)

## Common benchmark

Means across five paired seeds. Each method scores the same 84,029 active days at its own validation F1 cutoff. BA averages sensitivity and specificity. AP is the sum of precision times recall increments. [All metrics by seed](primary/runs.csv) include separate trapezoidal PR area, ROC area, error rates, scenario recall, threshold, counts and resource measurements. [Summary](summary.csv) gives sample SD, uncertainty and percentiles. Centralized controls apply to both partitions.

| Model | Sites | Accuracy % | BA % | Precision | Recall | F1 | AP | Seconds | MB sent |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | pooled | 99.980 | 98.15 | .967 | .963 | .965 | .995 | 1.693 | 0 |
| MLP | pooled | 99.094 | 86.18 | .253 | .732 | .354 | .264 | .748 | 0 |
| FedAvg | department | 94.947 | 81.12 | .043 | .672 | .079 | .045 | .643 | 1.116 |
| FedProx | department | 94.715 | 78.06 | .038 | .613 | .070 | .036 | .902 | 1.116 |
| Cyclic | department | 99.914 | 96.56 | .816 | .932 | .865 | .957 | 2.477 | 19.580 |
| Bagging | department | 99.936 | 94.17 | .900 | .884 | .889 | .952 | 1.474 | 15.010 |
| FedAvg | random | 94.013 | 77.73 | .029 | .553 | .054 | .025 | .615 | 1.116 |
| FedProx | random | 92.846 | 77.04 | .026 | .611 | .050 | .023 | .853 | 1.116 |
| Cyclic | random | 99.878 | 93.69 | .780 | .875 | .816 | .907 | 2.683 | 20.654 |
| Bagging | random | 99.890 | 92.99 | .823 | .860 | .832 | .920 | 1.371 | 16.894 |

Always-benign predicts 83,785 TN, 244 FN and no alerts. Accuracy is 99.7096%, balanced accuracy 50%, F1 and recall zero, precision undefined, constant-score AP .002904 and ROC area .5. Bagging reduces mean errors to 53.4. Cyclic misses fewer positive days (16.6 versus 28.4), but raises 56 versus 25 false alarms. Scenario 2 dominates with 226 positives, followed by scenario 1 with 16 and scenario 3 with two. A single rare event changes scenario 3 recall by 50 percentage points.

## Scaling bagging

[Client inventory](scale/clients.csv) plus [five-client reference](primary/clients.csv) provide the actual counts. Random partitioning balances users. Department partitioning shuffles intact departments, producing large differences in record count and attack prevalence. Seed 17 at five sites gives 196, 294, 0, 75 and 0 training positives. The single pooled profile uses the preparer's one-site IID mapping. The run table identifies it as pooled.

| Clients | Rounds | Department accuracy % | F1 | Seconds | MB | Model kB | Random F1 | Random seconds |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 3 | 40 | 99.939 | .897 | 2.681 | 17.34 | 196 | .838 | 2.245 |
| 5 | 24 | 99.936 | .889 | 1.474 | 15.01 | 183 | .832 | 1.371 |
| 7 | 17 | 99.832 | .747 | 1.195 | 13.74 | 179 | .761 | 1.280 |
| 10 | 12 | 99.745 | .663 | .826 | 10.49 | 153 | .764 | .926 |
| 20 | 6 | 99.766 | .585 | .544 | 6.39 | 121 | .477 | .571 |

The 7-site comparison uses 119 trees to finish a rotation. All others use 120. Limiting concurrent workers to five means larger deployments run in batches. Zero-positive department shards accounted for 49 of 100 site-seed combinations at 20 sites. Each example gets six rounds there versus 40 at three sites. Decreasing elapsed time reflects less total work per example. It does not demonstrate a scaling law. In a [rotating absence stress test](offline/runs.csv), one client skipped every third round, leaving 112 trees, .884 F1, 99.930% accuracy and 1.273 s. This mixes availability with budget loss.

## Decision and evidence

The five-seed department Pareto frontier contains FedAvg, MLP, bagging and XGBoost. Restricting it to federated models leaves FedAvg and bagging. FedAvg's 4,166 mean false alarms make it difficult to justify for detection despite its time. [Historical controls](../daily/parallel/README.md) include FedTree with 120 trees and .656 department F1 under a different implementation and weighting convention. The [ten-method experiment](../daily/analysis/README.md) also includes FedYogi, FedNova and the autoencoder. Their earlier budgets preclude ranking them directly against this table.

The simulator keeps raw observations out of the update messages. It still pools source files and evaluates centrally. The research contribution is the controlled measurement of this trade-off and the cost of policy errors. The [seven-site user-disjoint study](../daily/org_aee/README.md) and [protocol reconciliation](RECONCILIATION.md) address new-account generalization separately.
