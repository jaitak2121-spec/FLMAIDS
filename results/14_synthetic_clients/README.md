# Independent synthetic clients · Bagging versus Cyclic

**Separate simulation.** These results use five newly generated departmental populations. The CERT detectors, L1 requests and L2 TLS workloads are excluded.

[Five CSVs and generation protocol](../../synthetic/departments/README.md) · [Training code](../../src/departments/benchmark.py) · [Seed-level results](runs.csv) · [Summary](summary.csv) · [Transfers](transfers.csv)

## Test results

Each cell is the mean ± sample SD of ten runs on one fixed population. Percentages are displayed on a 0–100 scale. CSV rates are fractions and byte counts use decimal MB for display.

| Measure | FedXgbBagging | FedXgbCyclic |
|---|---:|---:|
| Accuracy | 99.238 ± 0.088 % | 98.745 ± 0.923 % |
| Balanced accuracy | 74.759 ± 2.411 % | 66.838 ± 3.592 % |
| Precision | 46.448 ± 5.008 % | 30.487 ± 10.172 % |
| Recall | 49.935 ± 4.902 % | 34.481 ± 7.873 % |
| F1 | 47.769 ± 2.616 % | 30.438 ± 6.532 % |
| False positive rate | 0.416 ± 0.110 % | 0.804 ± 0.969 % |
| Average precision | 43.260 ± 2.067 % | 23.560 ± 8.427 % |
| Training (s) | 1.373 ± 0.049 | 1.587 ± 0.079 |
| Upload (MB) | 0.359 ± 0.002 | 15.356 ± 0.856 |
| Download (MB) | 15.158 ± 0.126 | 15.112 ± 0.834 |
| Total traffic (MB) | 15.517 ± 0.128 | 30.469 ± 1.690 |
| Final model (MB) | 0.262 ± 0.002 | 0.244 ± 0.022 |

Bagging had higher F1 in 10/10 pairs and higher balanced accuracy in 9/10. It sent 49.1% less model data. Its mean recall was 49.94%. Always predicting benign scores 99.30% accuracy, 50% balanced accuracy and zero F1. Neither model beats that trivial baseline on mean raw accuracy.

![Paired detection and cost comparison](comparison.png)

[Vector figure](comparison.pdf) · [Client profiles](profile.csv) · [Per-client outcomes](by_department.csv)

## Department breakdown

Values in the split columns are malicious / total active days. The last two columns show mean test F1 using the same global validation cutoff for all departments within each run.

| Department | Train | Validation | Test | Bagging | Cyclic |
|---|---:|---:|---:|---:|---:|
| HR | 56 / 7,732 | 14 / 2,031 | 12 / 1,913 | 36.81% | 29.55% |
| Finance | 60 / 11,781 | 34 / 3,057 | 17 / 2,930 | 57.45% | 32.07% |
| IT | 179 / 16,705 | 25 / 4,297 | 38 / 4,118 | 47.70% | 31.15% |
| Operations | 155 / 31,813 | 55 / 8,106 | 55 / 7,963 | 51.57% | 34.39% |
| Sales | 158 / 20,707 | 51 / 5,393 | 32 / 5,170 | 33.62% | 19.70% |

## Common protocol

- Train on January–August 2025, calibrate on September–October and test on November–December. A simulated client uses only its own training matrix. The evaluation harness combines local validation scores and labels to maximize F1 separately per model and seed. Ties favor the lowest threshold. Apply it once to test scores. Compute global metrics from pooled test predictions before averaging across runs.
- Each fit uses 120 histogram trees, depth 5, base probability 0.5, positive weight 5, L2 regularization 1, row and column subsampling 0.9 and one XGBoost thread per worker. The common nominal learning rate is 0.4. Bagging scales it by five simultaneous contributors to 0.08 per tree. Cyclic applies 0.4 per sequential step. No hyperparameter search or EWMA.
- Each client adds 24 trees. Bagging trains five workers from one snapshot per round and appends deltas with Flower aggregate_bagging. Cyclic passes the updated ensemble through 120 sequential steps in repeated shuffled order. Seeds 17, 29, 43, 59, 71, 83, 97, 107, 127 and 149 set the paired client order and local sampling. Execution order alternates.
- Training wall time includes matrix creation, local updates, serialization, format conversion and aggregation. It excludes feature generation, scoring and network delays. Both directions use measured UBJ payload lengths. Bagging uploads one tree while Cyclic returns the full updated model. Both receive the current model when participating. Count each recipient separately and omit final deployment, validation traffic, TLS and headers. This is an in-process simulation with logical client isolation.
- Each department has different rates, schedules and incident mixtures. The same employees can recur across time. Ten model seeds quantify training variation only. No claim of generalization to real organizations or comparison with CERT follows from these scores.
