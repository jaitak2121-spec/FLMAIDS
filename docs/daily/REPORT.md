# FLMAIDS · Independent active user-day study

[Primary six-model research report](primary/README.md) · [Six-model results](primary/results.csv) · [Cyclic versus bagging](primary/README.md#cyclic-versus-bagged-boosting)

**The apparent F1 advantage is conditional.** Department FedXgbCyclic beat pooled XGBoost in two of three seeds, but pooled XGBoost had higher PR-AUC in every seed. Under random assignment, FedTree led federated F1 in all three runs with fewer false alarms than cyclic boosting. Both mean F1 differences were about 0.023 and both reversed in some paired account resamples.

[Detailed comparison and all ten methods](analysis/README.md) · [Full metrics CSV](analysis/all-methods.csv) · [Publication figures](analysis/README.md#figures) · [Department comparison](assigned/README.md)

![Per-seed F1 differences with paired account resampling](analysis/figures/paired.png)

## Population and outcome

The original study held out people and used an entire release to classify a user. This study holds out future dates and permits the same person to occur on different days. The unit is one active account-day. Each decision uses only events available by that day's end. The estimates are for retrospective same-day detection. They cannot be compared directly with the earlier user-level scores.

All 7,323 detailed answer IDs matched the raw event source, timestamp and actor. We excluded 50 cross-account records from positive attribution. There were 966 positive days among 330,452 active days, with 23 department groups including a missing-value group of 14 users.

| Period | Active days | Accounts | Positive days | S1 | S2 | S3 |
|---|---:|---:|---:|---:|---:|---:|
| Train · Jan–Oct 2010 | 209,182 | 1,000 | 565 | 59 | 492 | 14 |
| Validation · Nov–Dec 2010 | 37,241 | 918 | 157 | 10 | 143 | 4 |
| Test · Jan–May 2011 | 84,029 | 889 | 244 | 16 | 226 | 2 |

Eighteen accounts contributed all test positives. Scenario 2 represents 92.6% of positive test days. Scenario 3 has only two such days, so one missed day changes recall by 50 percentage points per seed. The 0.290% prevalence means a detector that never alerts achieves 99.71% accuracy with zero recall. Evaluate recall alongside precision, false alarms, F1 and PR area.

The [protocol](../DAILY_PROTOCOL.md) describes the prespecified chronological split, same-account labeling, ten-pass neural and 40-tree budgets, common transformations, locality tests and two learning-rate candidates per run. Validation average precision selected the rate. Validation F1 selected the cutoff. The test period was held fixed for all seeds.

## Results

All values below are means ± sample standard deviations across seeds 17, 29 and 43. These are three fits on the same dates. Their variability does not quantify uncertainty about a new time period. Pooled models were fitted once per seed. The same pooled reference appears in both plot panels. The random-user split is approximately IID by user assignment only. Its clients differ in the number of positive days. With department assignment, client sizes span 3,826 to 88,008 training days and seed 17 has two clients without a positive day.

| Method | Assignment | Recall | Precision | F1 | PR-AUC |
|---|---|---:|---:|---:|---:|
| XGBoost | Pooled | 0.348 ± 0.000 | 0.594 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 |
| MLP | Pooled | 0.683 ± 0.115 | 0.062 ± 0.002 | 0.114 ± 0.004 | 0.055 ± 0.002 |
| FedAvg | IID | 0.571 ± 0.352 | 0.027 ± 0.002 | 0.050 ± 0.006 | 0.026 ± 0.005 |
| FedAvg | Department | 0.495 ± 0.295 | 0.043 ± 0.008 | 0.075 ± 0.013 | 0.033 ± 0.007 |
| FedProx | IID | 0.552 ± 0.367 | 0.026 ± 0.004 | 0.049 ± 0.009 | 0.025 ± 0.005 |
| FedProx | Department | 0.363 ± 0.268 | 0.048 ± 0.032 | 0.076 ± 0.037 | 0.035 ± 0.014 |
| FedXgbBagging | IID | 0.210 ± 0.074 | 0.152 ± 0.114 | 0.147 ± 0.041 | 0.065 ± 0.035 |
| FedXgbBagging | Department | 0.157 ± 0.056 | 0.357 ± 0.524 | 0.163 ± 0.157 | 0.120 ± 0.134 |
| FedXgbCyclic | IID | 0.287 ± 0.137 | 0.252 ± 0.016 | 0.255 ± 0.067 | 0.194 ± 0.045 |
| FedXgbCyclic | Department | 0.374 ± 0.193 | 0.673 ± 0.215 | 0.462 ± 0.172 | 0.390 ± 0.223 |
| FedYogi | IID | 0.598 ± 0.171 | 0.052 ± 0.059 | 0.085 ± 0.086 | 0.038 ± 0.037 |
| FedYogi | Department | 0.710 ± 0.024 | 0.035 ± 0.018 | 0.066 ± 0.032 | 0.032 ± 0.020 |
| FedNova | IID | 0.572 ± 0.354 | 0.027 ± 0.002 | 0.050 ± 0.006 | 0.026 ± 0.005 |
| FedNova | Department | 0.499 ± 0.270 | 0.035 ± 0.009 | 0.065 ± 0.018 | 0.030 ± 0.007 |
| Federated autoencoder | IID | 0.454 ± 0.115 | 0.011 ± 0.001 | 0.021 ± 0.001 | 0.008 ± 0.001 |
| Federated autoencoder | Department | 0.374 ± 0.006 | 0.010 ± 0.000 | 0.019 ± 0.000 | 0.008 ± 0.000 |
| FedTree | IID | 0.255 ± 0.092 | 0.339 ± 0.055 | 0.278 ± 0.051 | 0.312 ± 0.028 |
| FedTree | Department | 0.184 ± 0.050 | 0.446 ± 0.096 | 0.253 ± 0.033 | 0.241 ± 0.052 |

### Additional detection metrics

| Method | Assignment | Accuracy | ROC-AUC | False positive rate | Average precision |
|---|---|---:|---:|---:|---:|
| XGBoost | Pooled | 0.9974 ± 0.0000 | 0.982 ± 0.000 | 0.00069 ± 0.00000 | 0.561 ± 0.000 |
| MLP | Pooled | 0.9692 ± 0.0047 | 0.941 ± 0.002 | 0.02995 ± 0.00508 | 0.056 ± 0.002 |
| FedAvg | IID | 0.9403 ± 0.0329 | 0.914 ± 0.013 | 0.05860 ± 0.03406 | 0.027 ± 0.005 |
| FedAvg | Department | 0.9637 ± 0.0241 | 0.924 ± 0.012 | 0.03494 ± 0.02498 | 0.033 ± 0.007 |
| FedProx | IID | 0.9420 ± 0.0330 | 0.912 ± 0.014 | 0.05690 ± 0.03419 | 0.026 ± 0.005 |
| FedProx | Department | 0.9684 ± 0.0279 | 0.902 ± 0.023 | 0.02980 ± 0.02872 | 0.036 ± 0.014 |
| FedXgbBagging | IID | 0.9922 ± 0.0038 | 0.922 ± 0.003 | 0.00551 ± 0.00400 | 0.076 ± 0.037 |
| FedXgbBagging | Department | 0.9924 ± 0.0058 | 0.934 ± 0.025 | 0.00512 ± 0.00581 | 0.120 ± 0.130 |
| FedXgbCyclic | IID | 0.9954 ± 0.0008 | 0.970 ± 0.008 | 0.00253 ± 0.00124 | 0.205 ± 0.045 |
| FedXgbCyclic | Department | 0.9976 ± 0.0005 | 0.970 ± 0.023 | 0.00056 ± 0.00045 | 0.402 ± 0.218 |
| FedYogi | IID | 0.9226 ± 0.0582 | 0.897 ± 0.022 | 0.07650 ± 0.05889 | 0.038 ± 0.038 |
| FedYogi | Department | 0.9320 ± 0.0288 | 0.910 ± 0.023 | 0.06737 ± 0.02887 | 0.032 ± 0.021 |
| FedNova | IID | 0.9402 ± 0.0331 | 0.914 ± 0.013 | 0.05875 ± 0.03424 | 0.027 ± 0.005 |
| FedNova | Department | 0.9589 ± 0.0226 | 0.919 ± 0.011 | 0.03980 ± 0.02331 | 0.031 ± 0.007 |
| Federated autoencoder | IID | 0.8736 ± 0.0362 | 0.805 ± 0.019 | 0.12515 ± 0.03665 | 0.009 ± 0.001 |
| Federated autoencoder | Department | 0.8903 ± 0.0012 | 0.791 ± 0.008 | 0.10818 ± 0.00122 | 0.008 ± 0.000 |
| FedTree | IID | 0.9963 ± 0.0005 | 0.964 ± 0.003 | 0.00157 ± 0.00081 | 0.311 ± 0.027 |
| FedTree | Department | 0.9969 ± 0.0003 | 0.951 ± 0.005 | 0.00074 ± 0.00043 | 0.246 ± 0.049 |

### Recall by scenario

| Method | Assignment | S1 | S2 | S3 |
|---|---|---:|---:|---:|
| XGBoost | Pooled | 0.562 ± 0.000 | 0.332 ± 0.000 | 0.500 ± 0.000 |
| MLP | Pooled | 0.750 ± 0.000 | 0.676 ± 0.125 | 1.000 ± 0.000 |
| FedAvg | IID | 0.729 ± 0.036 | 0.559 ± 0.381 | 0.667 ± 0.289 |
| FedAvg | Department | 0.708 ± 0.036 | 0.479 ± 0.317 | 0.500 ± 0.000 |
| FedProx | IID | 0.708 ± 0.036 | 0.540 ± 0.394 | 0.667 ± 0.289 |
| FedProx | Department | 0.500 ± 0.433 | 0.354 ± 0.273 | 0.333 ± 0.289 |
| FedXgbBagging | IID | 0.438 ± 0.108 | 0.192 ± 0.087 | 0.500 ± 0.000 |
| FedXgbBagging | Department | 0.396 ± 0.289 | 0.139 ± 0.080 | 0.333 ± 0.289 |
| FedXgbCyclic | IID | 0.500 ± 0.108 | 0.270 ± 0.141 | 0.500 ± 0.000 |
| FedXgbCyclic | Department | 0.417 ± 0.201 | 0.370 ± 0.206 | 0.500 ± 0.000 |
| FedYogi | IID | 0.500 ± 0.331 | 0.609 ± 0.162 | 0.167 ± 0.289 |
| FedYogi | Department | 0.604 ± 0.144 | 0.723 ± 0.027 | 0.167 ± 0.289 |
| FedNova | IID | 0.729 ± 0.036 | 0.560 ± 0.383 | 0.667 ± 0.289 |
| FedNova | Department | 0.729 ± 0.036 | 0.482 ± 0.292 | 0.500 ± 0.000 |
| Federated autoencoder | IID | 0.812 ± 0.000 | 0.423 ± 0.124 | 1.000 ± 0.000 |
| Federated autoencoder | Department | 0.812 ± 0.000 | 0.338 ± 0.007 | 1.000 ± 0.000 |
| FedTree | IID | 0.625 ± 0.000 | 0.227 ± 0.100 | 0.500 ± 0.000 |
| FedTree | Department | 0.562 ± 0.062 | 0.155 ± 0.051 | 0.500 ± 0.000 |

### Cost of the selected fit

Flower reports encoded model payloads. FedTree uses an in-memory estimate. Timing includes implementation overhead detailed in the protocol.

| Method | Assignment | Seconds | Payload (MB) | Model (kB) |
|---|---|---:|---:|---:|
| XGBoost | Pooled | 5.327 ± 0.415 | 0.000 ± 0.000 | 45.567 ± 0.000 |
| MLP | Pooled | 0.632 ± 0.075 | 0.000 ± 0.000 | 7.037 ± 0.000 |
| FedAvg | IID | 0.698 ± 0.043 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| FedAvg | Department | 0.704 ± 0.063 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| FedProx | IID | 1.008 ± 0.137 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| FedProx | Department | 1.002 ± 0.084 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| FedXgbBagging | IID | 1.224 ± 0.084 | 0.747 ± 0.047 | 40.017 ± 1.422 |
| FedXgbBagging | Department | 1.306 ± 0.153 | 0.696 ± 0.053 | 38.675 ± 1.905 |
| FedXgbCyclic | IID | 1.316 ± 0.093 | 1.747 ± 0.052 | 43.591 ± 0.947 |
| FedXgbCyclic | Department | 1.196 ± 0.036 | 1.659 ± 0.099 | 40.905 ± 2.443 |
| FedYogi | IID | 0.717 ± 0.016 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| FedYogi | Department | 0.717 ± 0.079 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| FedNova | IID | 0.737 ± 0.049 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| FedNova | Department | 0.755 ± 0.140 | 0.517 ± 0.000 | 7.037 ± 0.000 |
| Federated autoencoder | IID | 0.783 ± 0.008 | 0.318 ± 0.000 | 5.169 ± 0.000 |
| Federated autoencoder | Department | 0.914 ± 0.168 | 0.318 ± 0.000 | 5.169 ± 0.000 |
| FedTree | IID | 11.098 ± 0.390 | 7.282 ± 0.000 | 91.713 ± 0.000 |
| FedTree | Department | 10.094 ± 0.546 | 7.282 ± 0.000 | 91.713 ± 0.000 |

## What the results support

- **Department clients.** FedXgbCyclic detected an average 91.3 of 244 positive days and raised 47 false alarms, using 1.659 MB of model payload over 40 visits. Seed 43 detected only 45 days. The seed changes both site membership and visit order, so this study cannot identify the cause. Pooled XGBoost ranked days more effectively by PR-AUC (0.561 versus 0.390). Its pooled training conflicts with a requirement to keep training records local.
- **Random-user clients.** Horizontal FedTree led federated F1 (0.278) and PR-AUC (0.312), against 0.255 and 0.194 for cyclic boosting. The F1 difference is small relative to seed variation. Its 91.7 kB native model and 120 histogram level exchanges make it a distinct engineering choice. The estimated 7.282 MB is not a measured wire cost.
- **Higher recall.** Department FedYogi detected 173.3 positive days on average but raised 5,644.7 false alarms. At that operating point, roughly 3.5% of alerts were true positives by mean precision. Comparing at a prespecified review capacity on a fresh validation window is more useful than treating recall alone as decisive.
- **Low payload.** The federated autoencoder sent the least model data (0.318 MB) but its department PR-AUC was only 0.008. It fits all training examples including 565 positive days without using labels in the reconstruction loss. Unusual activity can be benign, and familiar malicious patterns can reconstruct well. Supervised validation chooses its learning rate and anomaly threshold. The compact bottleneck and two-rate search are preliminary.
- **Scope.** Site training is logically separated. There are no independent machines, network controls or adversarial tests. The trusted offline preprocessing and central holdout would need governance in deployment. Client IDs, activity data, checkpoints and individual predictions are excluded from the public artifacts.

## Future transport and model privacy

Use the same authenticated transport evaluation for every method. [ML-KEM](https://csrc.nist.gov/pubs/fips/203/final) establishes shared secrets. [OpenSSL hybrid groups](https://docs.openssl.org/master/man3/SSL_CONF_cmd/) offer a possible classical and post-quantum key exchange in TLS. Check actual negotiation, endpoint authentication, certificate support, downgrade handling, connection reuse and latency in the selected Flower or FedTree stack. No post-quantum deployment or timings were tested. The protocol does not intrinsically favor a classifier.

A cyclic coordinator can inspect each client's incremental trees after decryption. A requirement to conceal individual updates would materially change the recommendation. Numeric MLP updates are more amenable to secure sums. FedNova needs compatible normalization and FedYogi needs server state. Histograms require their own protection and small bins can be revealing. Summing serialized trees is invalid. The [security plan](../../src/security/README.md) separates these threats. Treat transport compatibility as a future integration test.

## Figure guide

Points and error bars show means and sample standard deviations. Curves average interpolated values across seeds on shared horizontal grids. Area metrics are computed on each original curve before averaging. The ROC false-positive axis and validation AP axis are logarithmic. The PR dotted line is test prevalence. Validation progress is a fraction of epochs or tree budget. Confusion heatmaps show mean counts with shading scaled within each column. The FedTree asterisk flags the native backend and its distinct cost accounting. The four neural classifiers have identical communication volume and can overlap in the tradeoff plot.

### Detection by client assignment

![Detection by client assignment](figures/distribution.png)

### Precision–recall curves

![Precision–recall curves](figures/precision-recall.png)

### ROC curves

![ROC curves](figures/roc.png)

### Validation convergence

![Validation convergence](figures/validation.png)

### Recall by scenario

![Recall by scenario](figures/scenarios.png)

### Confusion counts

![Confusion counts](figures/confusion.png)

### Communication volume

![Communication volume](figures/communication.png)

### Training time

![Training time](figures/time.png)

### Saved model size

![Saved model size](figures/size.png)

### F1 versus communication cost

![F1 versus communication cost](figures/tradeoff.png)
