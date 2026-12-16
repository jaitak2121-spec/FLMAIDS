# FLMAIDS six-model research report

**FedXgbCyclic is the candidate to validate next for a detection-first deployment with local training.** It led the four primary federated methods on mean F1 and PR-AUC and had the fewest mean false alarms in both partitions. This recommendation assumes that operators can afford 40 sequential exchanges. Final selection depends on an operational recall target and the cost of missed incidents.

[Full Markdown table](results.md) · [Summary CSV](results.csv) · [30 selected fits](seeds.csv) · [Validation trajectories](convergence.csv) · [Frozen configuration](configuration.json) · [Protocol](../../DAILY_PROTOCOL.md)

## Evidence and scope

These are the repository's independent implementations, including FedProx and FedXgbBagging. The study uses no external team scores. The checkpoint audit replayed both candidates per run and reproduced all four existing aggregate files. It checked training shard hashes, department integrity, identical test features and labels, selected rates, validation thresholds and checkpoint predictions. Locality tests exercised federated training with the pooled training file removed. All methods use 16 count and volume features on the same 84,029 future active days. See the [workflow and split](../../../README.md#data-and-experimental-configuration).

![Random whole users](iid.png)

![Whole departments](department.png)

**Figures 1 and 2.** Each seed (17, 29, 43) has equal weight. Test curves average piecewise linear paths at the union of observed coordinates, retaining both endpoints of vertical jumps. Areas agree with the arithmetic means of full per-seed trapezoidal areas even though the ROC view stops at FPR 0.25. The convergence panels average recorded validation AP at each round. The two horizontal lines show the final pooled references. Validation AP uses the stepwise definition used for rate selection. The logs lack per-round trapezoidal PR areas. The scenario panels use independent validation F1 cutoffs per fit. Legends and whiskers report sample SD across seeds. This spread describes assignment and training variability under fixed dates. Symmetric error bars may cross zero.

## Cyclic versus bagged boosting

![Matched boosting budgets](boosting.png)

| Assignment | Seed | Cyclic F1 | Bagged F1 | Cyclic false alarms | Bagged false alarms |
|---|---:|---:|---:|---:|---:|
| IID | 17 | 0.183 | 0.102 | 94 | 723 |
| IID | 29 | 0.314 | 0.155 | 292 | 578 |
| IID | 43 | 0.267 | 0.183 | 249 | 84 |
| Department | 17 | 0.525 | 0.343 | 9 | 2 |
| Department | 29 | 0.594 | 0.064 | 85 | 959 |
| Department | 43 | 0.268 | 0.081 | 47 | 326 |

Cyclic F1 and PR-AUC exceeded bagging in all six pairs. False alarms favored cyclic in four. At seed 17 with departments, bagging issued only two false alarms but caught 51 positive days versus 90 for cyclic. At seed 29 it issued 959 and caught 40 versus 139 for cyclic. A low mean alone conceals this sensitivity.

Each strategy makes 40 local tree additions at depth three and tests two nominal rates. Each site contributes eight trees. Cyclic passes the updated booster to the next site. Bagging fits five updates against one incoming model and divides the rate by five. Each federated model therefore sees 1,673,456 row–tree combinations versus 8,367,280 centrally. Training order, effective shrinkage and serialization differ together. This comparison cannot isolate their causal contributions.

The mean department payload fell from 1,658,895 bytes with cyclic to 695,675 with bagging. Bagging permits concurrent site updates in eight rounds. Cyclic needs 40 ordered visits and may be sensitive to delay and site availability. Serial local simulation provides no distributed speedup estimate. Testing more clients, variable network delay and dropout is required before claiming scalability.

## Interpreting the trade-off

- **Centralized comparison.** Department cyclic retained 105.2 ± 39.1% of pooled XGBoost F1 and 69.5 ± 39.8% of its PR-AUC. Retention averages 100 × federated score / centralized score within each seed and family. A ratio above 100% can occur at a particular operating point. The [paired account analysis](../analysis/README.md) includes zero in the interval for the F1 difference. Pooled XGBoost ranked cases better by PR-AUC in all three seeds.
- **Alarm budget.** Department FedAvg detected 49.5% of malicious days compared with cyclic's 37.4%, at 2,927 versus 47 mean false alarms. FedProx averaged 2,497 false alarms and 36.3% recall. The two federated MLPs used 516,600 bytes each. FedAvg had lower department F1 spread (0.013) than cyclic (0.172), but a much lower mean (0.075). No primary method satisfies a demonstrated deployment requirement.
- **Evidence limits.** There are 244 positives in 84,029 test days, contributed by 18 accounts. Scenario 2 accounts for 226 positives and scenario 3 only two from one account. Employee overlap, campaign persistence and use of one chronological window limit generalization. This is end-of-day detection. It cannot establish pre-request access-control performance.
- **Accounting.** Seconds are measured per selected fit on the M2, including client loading and aggregation but excluding validation scoring and test evaluation. Concurrent seed jobs can affect timing. File bytes measure serialized checkpoints. Flower counts bidirectional model array payloads including array headers. These counts estimate communication and omit protocol framing, security, other metadata and centralized collection costs. Search totals in seeds.csv include both candidates. Shared offline preprocessing and a trusted evaluator mean that logical locality alone gives no privacy guarantee.

## Figure downloads

Each PNG is 300 dpi. The PDF and SVG exports are vector figures.

| Comparison | PNG | SVG | PDF |
|---|---|---|---|
| iid | [PNG](iid.png) | [SVG](iid.svg) | [PDF](iid.pdf) |
| department | [PNG](department.png) | [SVG](department.svg) | [PDF](department.pdf) |
| boosting | [PNG](boosting.png) | [SVG](boosting.svg) | [PDF](boosting.pdf) |
| f1 | [PNG](f1.png) | [SVG](f1.svg) | [PDF](f1.pdf) |
| pr-auc | [PNG](pr-auc.png) | [SVG](pr-auc.svg) | [PDF](pr-auc.pdf) |
| precision-recall | [PNG](precision-recall.png) | [SVG](precision-recall.svg) | [PDF](precision-recall.pdf) |
| distribution | [PNG](distribution.png) | [SVG](distribution.svg) | [PDF](distribution.pdf) |
| false-positives | [PNG](false-positives.png) | [SVG](false-positives.svg) | [PDF](false-positives.pdf) |
| communication | [PNG](communication.png) | [SVG](communication.svg) | [PDF](communication.pdf) |
| time | [PNG](time.png) | [SVG](time.svg) | [PDF](time.pdf) |
| size | [PNG](size.png) | [SVG](size.svg) | [PDF](size.pdf) |
| retention | [PNG](retention.png) | [SVG](retention.svg) | [PDF](retention.pdf) |

[Reproduction instructions](../../../README.md#run-the-user-day-benchmark) · [Plotting source](../../../src/unified/primary.py)
