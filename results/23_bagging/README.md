# Study 23 · How many extra alerts does higher recall require?

**The 95.55% balanced accuracy target was met on CERT only.** The cited MAIDS value is ordinary accuracy on a separate evaluation. It cannot establish a head-to-head ranking.

| Cohort and validation objective | Balanced accuracy | Precision | Recall | F1 | Caught | Missed | False alarms |
|---|---:|---:|---:|---:|---:|---:|---:|
| CERT original | 98.72% | 86.01% | 97.50% | 91.07% | 237.9 | 6.1 | 42.4 |
| CERT F1 | 97.33% | 93.71% | 94.67% | 94.12% | 231.0 | 13.0 | 15.8 |
| CERT balanced accuracy | 99.78% | 44.31% | 100.00% | 60.14% | 244.0 | 0.0 | 368.5 |
| Synthetic original, 240 trees | 77.90% | 70.28% | 55.97% | 62.16% | 86.2 | 67.8 | 37.2 |
| Synthetic balanced accuracy, 480 trees | 93.78% | 11.87% | 92.73% | 20.91% | 142.8 | 11.2 | 1,134.2 |
| Synthetic balanced accuracy, 900 trees | 93.33% | 14.68% | 90.39% | 25.23% | 139.2 | 14.8 | 816.8 |

Each row averages individual fits. The counts are active employee-days per run. Mean F1 and precision are computed before averaging. See [all rules and sample SDs](summary.csv), [180 evaluation rows](runs.csv), [full paper table](paper/operating.tex), [per-site results](departments.csv) and [synthetic costs](fit_costs.csv).

![Accuracy and false alarm trade-offs](operating_points.png)

## Decision

Keep the original defaults. The CERT F1 rule saves 26.6 false alarms but misses another 6.9 days per run. The original 98.72% remains the primary CERT result. The earlier retrospective 99.10% is a separate analysis. None of the new rules was used for historical security tests.

The synthetic 480-tree BA rule catches 51 of 61 episode starts versus 17.2 for the original. It also generates about 19 additional false alarms per extra true detection. The original 240-tree model has the strongest F1 in this synthetic follow-up. The [prior sequence experiment](../22_edition/README.md) is a separate cutoff comparison. No incidence, labels, file destinations or authorization attributes were changed. Legitimate bursts and misuse overlap by design.

![Alert burden by site](workload.png)

## Protocol

* CERT uses ten frozen six-component Bagging fits from [Study 20](../20_investigation/README.md). All raw test scores matched the saved arrays. Compare arithmetic mean, trimmed mean dropping the highest and lowest probability per row and a half-weight mix of the full mean and the two metadata models. Fit the raw F1 anchor on validation and test current EWMA weights 0.25, 0.5, 0.75 and 1. State is per employee and resets at split boundaries. [Validation](cert_validation.csv) · [Locked rules](cert_locked.csv) · [Anchors](anchors.csv).
* The [original five files](../../synthetic/departments/README.md) are checked against the archived hashes. Training uses January–August, validation September–October and evaluation November–December 2025. Five parallel local fits contribute one tree each round. Profile, sequence and workload-adjusted residual views use earlier employee activity and the current day. Future records, incident flags, user identifiers and scenario labels never enter the training matrix as predictors. [Component parameters and costs](components.csv) · [Validation](synthetic_validation.csv) · [Locked rules](synthetic_locked.csv).
* The first validation pass compared eight blends of the eight 120-tree components. The selected 480-tree mix averages each pair and weights profile at 25% and sequence at 75%. The second pass uses two 450-tree sequence components of depth 3 and 5 with positive weights 5 and 30 and learning rate 0.032. It compares unchanged scores with two causal amplifications using the larger of the previous score and half the score two active days earlier within the window. [Validation](long_validation.csv) · [Locked rules](long_locked.csv) · [Component costs](long_costs.csv).
* For each seed, select the validation cutoff maximizing BA, maximizing BA subject to the original validation FPR, or maximizing F1. Use the highest mean validation objective to choose the variant across seeds. The cap applies only to validation. Test FPR can increase. The second search followed the first validation review. The historical test cohorts were previously studied, so these are exploratory results.
* [New simulator draws](replications.csv) use separate prespecified seed sets per search. Each row averages the same five fitted training seeds. Different population draws preclude a paired transfer comparison. No population mean reached 95.55%. A single best seed is not the overall result. The simulator does not represent field validation.

## Reproduce

Use the project environment and the private CERT cache and checkpoints from Study 20. For a synthetic-only replay call synthetic() from src.target23.run then run the long module. The combined report requires both cohorts. Choose a fresh directory to keep all archived runs intact.

```sh
export STUDY23="$(mktemp -d "$PWD/results/replay23-XXXXXX")"
export OMP_NUM_THREADS=1
python -m src.target23.run
python -m src.target23.long
python -m src.target23.report
python -m pytest -q tests
```

The public report generates comparison tables and figures from aggregate outputs. The complete manuscript uses the private Study 22 LaTeX source. Timings vary with host load. Application payload excludes TLS overhead.
