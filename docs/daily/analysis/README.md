# What explains the F1 differences?

**The measured advantage depends on the operating point, the client assignment and the test population.** The strongest evidence for cyclic boosting on department clients is its combination of more true alerts and fewer false alerts on average. Its F1 gain over pooled XGBoost reverses in seed 43. Horizontal FedTree leads the federated IID runs through higher precision, despite lower mean recall than cyclic boosting. Neither comparison establishes a general winner.

[Complete results table](all-methods.csv) · [Per-seed measurements](../runs.csv) · [Figures](#figures) · [Protocol](../../DAILY_PROTOCOL.md) · [Reproduction](#reproduction)

![Paired F1 differences by seed with account-resampling ranges](figures/paired.png)

## 1. Department clients and centralized XGBoost

At a fixed decision rule, F1 = 2TP / (2TP + FP + FN). Every run has 244 positive test days, so the denominator simplifies to 244 + TP + FP. The table uses each model's own validation-selected cutoff. Pooled predictions were identical across seeds.

| Model | Seed | Nominal rate | Cutoff | TP | FP | FN | Precision | Recall | F1 | Difference vs pooled | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Central XGBoost | All | 0.2 | 0.0839 | 85 | 58 | 159 | .594 | .348 | .4393 | — | .561 |
| FedXgbCyclic | 17 | 0.2 | 0.4801 | 90 | 9 | 154 | .909 | .369 | .5248 | +.0855 | .482 |
| FedXgbCyclic | 29 | 0.2 | 0.2191 | 139 | 85 | 105 | .621 | .570 | .5940 | +.1547 | .553 |
| FedXgbCyclic | 43 | 0.1 | 0.2275 | 45 | 47 | 199 | .489 | .184 | .2679 | −.1714 | .135 |

**Three different explanations emerge.** Seed 17 avoided 49 false alarms while gaining five detections. Seed 29 found 54 more positives at the cost of 27 more false alarms. Seed 43 lost 40 detections and saved just 11 false alarms. The mean is 0.4622 versus 0.4393, a paired difference of **+0.0229 ± 0.1718** (sample SD). Omitting seed 29 changes it to −0.0430. We average the three F1 values directly, since F1 is nonlinear.

The gain comes mainly from scenario 2. Across the three fits cyclic detected 11 more, 54 more and 39 fewer S2 days than pooled XGBoost. Its mean S1 recall was lower (41.7% versus 56.3%). S3 recall was tied at 50%. These are repeated scores on the same days.

**Ranking and alert decisions disagree.** Pooled PR-AUC was higher in every seed. Its mean ROC-AUC was .982 versus .970. Pooled validation F1 was .606 and fell to .439 on test. Cyclic averaged .490 on validation and .462 on test. Seed 43 had the highest cyclic validation F1 (.552) and the lowest test F1 (.268). A model that orders examples well can still lose at one threshold when its score distribution or class mix changes. Different models' numerical cutoffs are not directly comparable probabilities.

A possible mechanism is that sequential trees fit site-specific residuals. Each of five sites contributes eight trees regardless of whether it has 3,826 or 88,008 training days. Seed 17 has two sites with no positive day. A small site's examples can therefore influence the ensemble differently from pooled fitting. Site composition, visit order and selected rate vary together. We cannot isolate which caused the observed changes.

## 2. Why FedTree led federated IID F1

| Seed | FedTree TP / FP | Cyclic TP / FP | FedTree F1 | Cyclic F1 | Difference | FedTree PR-AUC | Cyclic PR-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| 17 | 37 / 55 | 34 / 94 | .2202 | .1828 | +.0374 | .286 | .157 |
| 29 | 80 / 183 | 100 / 292 | .3156 | .3145 | +.0011 | .342 | .244 |
| 43 | 70 / 156 | 76 / 249 | .2979 | .2671 | +.0307 | .308 | .182 |

FedTree had the highest federated IID F1 in all three seeds. Cyclic was second by mean F1. In seed 17 FedYogi was second at .1842. On average, FedTree avoided 80.3 false alarms and missed 7.7 additional positives relative to cyclic. Precision increased from .252 to .339, while recall decreased from .287 to .255. The precision gain was enough to lift mean F1 from .255 to .278. On seed 29 the exchange of 20 detections for 109 fewer false positives left a near tie.

FedTree's mean PR-AUC was .312 versus .194 for cyclic, even though its ROC-AUC was slightly lower (.964 versus .970). PR-AUC puts the precision of rare positive alerts in view. FedTree's validation PR-AUC of .304 held up on the later window. Cyclic moved from .283 to .194. Their validation F1 ordering was the reverse of their test ordering (.326 versus .409).

The official horizontal trainer merges local gradient and Hessian histograms before choosing shared splits. Each tree can draw on positive evidence across all five shards. Random-user shards had similar sizes but 32–165 positives each. A cyclic tree sees just one shard. This provides a plausible explanation for the precision difference. The experiment also changes binning, implementation and effective row exposure, so it cannot establish a causal benefit of histogram aggregation. The IID F1 ordering reverses on department clients, where FedTree averaged .253 versus .462 for cyclic.

### How stable are these differences?

The [paired results](differences.csv) use the same seed and test dates. [Sensitivity estimates](robustness.csv) distinguish seed variation from test-account variation. We resampled 889 accounts with replacement 10,000 times, retaining all days of each account. Each draw uses the same account multiplicities across all models and seeds. We recomputed F1 separately per fit and then averaged paired differences.

| Comparison | Wins | Mean difference ± seed SD | Middle 95% of paired account draws |
|---|---:|---:|---:|
| Department cyclic − central XGBoost | 2/3 | +.0229 ± .1718 | −.1253 to +.1371 |
| IID FedTree − cyclic | 3/3 | +.0231 ± .0193 | −.1164 to +.1370 |

Both ranges include zero. Only 18 accounts contributed any test positives. The resampling exercise conditions on fitted models and the same test calendar. It assumes exchangeable accounts and cannot account for shared campaigns, departmental dependence, retraining or future time periods. It is a sensitivity analysis, not a significance claim.

## 3. Why the daily task scores lower

The [earlier study](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/docs/RESULTS.md) labeled one row per user using the entire release and held out 200 users at random with stratification. The daily study asks whether a particular active day contains an attributed malicious event. An employee with any incident previously contributed one positive row. In the new data the same 70 accounts contributed 15,450 active days, of which **966 were positive and 14,484 negative**. A persistent user characteristic can thus help the original task while generating many false alarms on the daily task.

| Method | Earlier F1 | Daily F1 | Comparison |
|---|---:|---:|---|
| Central XGBoost | .904 | .439 | Pooled |
| Central MLP | .591 | .114 | Pooled |
| FedAvg | .273 | .050 | Approximate IID |
| FedXgbCyclic | .826 | .255 | Approximate IID |
| FedTree | .503 | .278 | Approximate IID |
| FedXgbCyclic | .851 | .462 | Earlier label/size skew versus departments |

The last row also changes how sites are formed. The original skew used class-specific Dirichlet proportions. The new split preserves entire departments. Even IID changed from balancing classes to assigning whole users independently of labels.

**Imbalance.** The positive fraction dropped from 14/200 (7%) to 244/84,029 (0.2904%), about 24-fold. One tenth of one percent false positives now means about 84 false alerts. A classifier predicting all negatives reaches 99.71% accuracy and zero recall.

To isolate the arithmetic effect of prevalence, let π be the positive fraction, r recall and f the false positive rate. At unchanged rates, expected F1 is 2πr / [π(1 + r) + (1 − π)f]. We applied this identity per seed before averaging. The last two columns below are hypothetical case mixes only.

| Model | Recorded earlier F1 | Recorded daily F1 | Earlier rates at daily prevalence | Daily rates at 7% |
|---|---:|---:|---:|---:|
| Pooled XGBoost | .904 | .439 | .277 | .513 |
| Cyclic IID | .826 | .255 | .199 | .422 |
| FedTree IID | .503 | .278 | .151 | .394 |

For pooled XGBoost the daily FPR improved from 1.61% to 0.069%, while recall dropped from 100% to 34.8%. Restoring the old prevalence arithmetically only lifts the daily score to .513. The class mix matters, but the operating rates also changed substantially. The historical FPR is estimated from only 186 negatives per seed. These calculations do not identify the fraction of the gap attributable to imbalance.

**Features and time.** Summing the 16 daily columns by account exactly reproduced every raw count in the earlier feature file. The daily model loses cumulative frequency, duration and activity cessation cues. It gains date specificity. The new pipeline also applies log1p and standardization in place of min–max scaling. The transforms preserve ordering in exact arithmetic, making the aggregation window a more plausible tree-model difference than rescaling alone. Neural training can respond differently to scale. No feature ablation was run.

The time split changes what can be learned. Validation had 0.422% positive days versus 0.290% in test. Four of the 18 test-positive accounts had earlier attributed positives. The test set therefore contains a mix of ongoing and newly observed activity. Differences between validation and test are compatible with changing prevalence, activity patterns and validation selection optimism. These observations cannot separately measure temporal drift.

**Thresholds.** The original cutoff was 0.5. The following diagnostic applies that one historically specified value to the already fitted daily tree scores. There was no test-set sweep or reselection. No published predictions or thresholds were replaced.

| Daily method | Recorded F1 at validation cutoff | Diagnostic F1 at 0.5 |
|---|---:|---:|
| Central XGBoost | .439 | .230 |
| Department cyclic | .462 | .268 |
| IID cyclic | .255 | .188 |
| IID FedTree | .278 | .196 |

Pooled XGBoost at 0.5 detected 32 positives with two false alarms, compared with 85 and 58 at its locked cutoff. Both headline orderings persist on average at 0.5. Validation-selected cutoffs improved these daily results relative to that fixed rule. They cannot explain the full decline from the earlier study. The [operating points](operating-points.csv) and [historical checks](historical.csv) give the inputs. The earlier weighted trees, unweighted daily trees, optimizer changes and different splits also prevent an isolated attribution.

## 4. What was matched across tree methods?

All selected models used 40 trees, maximum depth three, gamma zero, unweighted binary logistic training and two nominal rate candidates (.1 and .2). Models were compared at final budget, with no early stopping. The same validation selection rule was applied to both candidates for every fit. Forty trees at the depth limit do not guarantee identical leaf counts.

| Method | Trees added per update | Training rows available to each tree | Approximate row–tree exposures | Effective shrinkage candidates |
|---|---|---|---:|---|
| Central XGBoost | 1 per boosting step | All 209,182 | 8,367,280 | .1, .2 |
| FedXgbCyclic | 1 per visit, 40 visits | One site | 1,673,456 | .1, .2 |
| FedXgbBagging | 5 parallel, 8 rounds | One site per tree | 1,673,456 | .02, .04 |
| Horizontal FedTree | 1 shared, 120 level exchanges | All sites through histograms | 8,367,280 | .1, .2 |

Exposure counts multiply participating training rows by trees, assuming full row sampling. They are neither operation counts nor bytes sent. For cyclic and bagging each row participates in eight local trees. Bagging divides nominal shrinkage by five because each round adds five simultaneous contributions. FedTree uses the pinned trainer's 32-bin default and server cut proposal. XGBoost uses its histogram defaults. Every tree fit selected nominal .2 except department cyclic seed 43 (.1). Equal grid sizes give equal trial counts, not equal tuning coverage or computation. A future comparison should separately match exposure, wall time and communication, vary site order while holding membership fixed, and repeat on untouched later periods.

## 5. Exact measurement contract

- **Observation.** One row for a user with at least one event on a log-local calendar date. Predict at that day's close. Count all file, HTTP, device, logon and email rows separately, then count each source outside [07:00, 19:00). Add Logon, Logoff, Connect and Disconnect counts, total recorded email size and attachment count. These 16 values are the only inputs. No text, identifiers, department, scenario, future aggregates or inactive days.
- **Target.** Match the official r4.2 detailed observables on event ID, source, timestamp and actor. At least one matching event by the named insider makes that user-day positive. Other active days are negative. All 7,323 observables matched. Fifty cross-account records did not independently confer positives. This can miss compromised-account activity.
- **Preprocessing.** Apply log1p then fit per-feature means and population standard deviations on training days only. Apply the frozen transform to validation and test. For each seed shuffle whole users or whole December 2009 LDAP departments (including an unknown group), then allocate round-robin to five clients. Neither assignment uses labels. Seeds are 17, 29 and 43. All methods share days, labels and transformations. Pooled baselines train once per seed on the union.
- **Decision.** Select the candidate with highest final validation average precision, resolving ties by listed rate order. Among unique validation score thresholds maximize positive-class F1 using score ≥ cutoff. Equal maxima use the lowest threshold. Lock that decision before scoring test. The autoencoder uses mean squared reconstruction error on standardized inputs and fits all training rows without filtering by label. Only model selection and cutoff choice use its validation labels. AP is stepwise. Reported PR-AUC uses trapezoidal integration.

| Inclusive dates | Accounts | Negative days | Positive days | S1 / S2 / S3 |
|---|---:|---:|---:|---|
| Train · 2010-01-02 through 2010-10-31 | 1,000 | 208,617 | 565 | 59 / 492 / 14 |
| Validation · 2010-11-01 through 2010-12-31 | 918 | 37,084 | 157 | 10 / 143 / 4 |
| Test · 2011-01-01 through 2011-05-17 | 889 | 83,785 | 244 | 16 / 226 / 2 |

This is detection on future days in a monitored workforce. Employees may recur across periods. It does not measure novel-employee generalization or prediction before an event. Scenario 3 has two test days from one account. Its recall is especially fragile.

## 6. Complete results

[Download the full 20-row table](all-methods.csv). All entries are mean ± sample SD across three seeds. Centralized rows repeat the identical pooled reference in each comparison. The two panels therefore represent 54 selected fits. Rates are fractions, FPR is FP / (FP + TN), MB and kB use decimal units. The CSV records exact bytes.

Training seconds and payload cover the selected fit. Flower counts model arrays in both directions. FedTree uses an in-memory histogram and node-copy estimate marked with an asterisk. Pooled traffic excludes initial data collection. Control messages, network overhead and transport security are excluded. Runtime includes framework-specific overhead, including repeated matrix construction for central XGBoost and native startup and evaluation for FedTree. Concurrent seed processes shared the host. Model sizes use native serialization. See [measurement details](../../DAILY_PROTOCOL.md#accounting) and [search totals](../runs.csv).

### Random users · approximate IID

| Method | Accuracy | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | 0.9974 ± 0.0000 | 0.594 ± 0.000 | 0.348 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 | 0.982 ± 0.000 | 0.00069 ± 0.00000 |
| MLP | 0.9692 ± 0.0047 | 0.062 ± 0.002 | 0.683 ± 0.115 | 0.114 ± 0.004 | 0.055 ± 0.002 | 0.941 ± 0.002 | 0.02995 ± 0.00508 |
| FedAvg | 0.9403 ± 0.0329 | 0.027 ± 0.002 | 0.571 ± 0.352 | 0.050 ± 0.006 | 0.026 ± 0.005 | 0.914 ± 0.013 | 0.05860 ± 0.03406 |
| FedProx | 0.9420 ± 0.0330 | 0.026 ± 0.004 | 0.552 ± 0.367 | 0.049 ± 0.009 | 0.025 ± 0.005 | 0.912 ± 0.014 | 0.05690 ± 0.03419 |
| FedXgbBagging | 0.9922 ± 0.0038 | 0.152 ± 0.114 | 0.210 ± 0.074 | 0.147 ± 0.041 | 0.065 ± 0.035 | 0.922 ± 0.003 | 0.00551 ± 0.00400 |
| FedXgbCyclic | 0.9954 ± 0.0008 | 0.252 ± 0.016 | 0.287 ± 0.137 | 0.255 ± 0.067 | 0.194 ± 0.045 | 0.970 ± 0.008 | 0.00253 ± 0.00124 |
| FedYogi | 0.9226 ± 0.0582 | 0.052 ± 0.059 | 0.598 ± 0.171 | 0.085 ± 0.086 | 0.038 ± 0.037 | 0.897 ± 0.022 | 0.07650 ± 0.05889 |
| FedNova | 0.9402 ± 0.0331 | 0.027 ± 0.002 | 0.572 ± 0.354 | 0.050 ± 0.006 | 0.026 ± 0.005 | 0.914 ± 0.013 | 0.05875 ± 0.03424 |
| Fed. autoencoder | 0.8736 ± 0.0362 | 0.011 ± 0.001 | 0.454 ± 0.115 | 0.021 ± 0.001 | 0.008 ± 0.001 | 0.805 ± 0.019 | 0.12515 ± 0.03665 |
| FedTree\* | 0.9963 ± 0.0005 | 0.339 ± 0.055 | 0.255 ± 0.092 | 0.278 ± 0.051 | 0.312 ± 0.028 | 0.964 ± 0.003 | 0.00157 ± 0.00081 |

| Method | Time (s) | Payload (MB) | Model (kB) | S1 recall | S2 recall | S3 recall |
|---|---:|---:|---:|---:|---:|---:|
| XGBoost | 5.327 ± 0.415 | 0.000 ± 0.000 | 45.567 ± 0.000 | 0.562 ± 0.000 | 0.332 ± 0.000 | 0.500 ± 0.000 |
| MLP | 0.632 ± 0.075 | 0.000 ± 0.000 | 7.037 ± 0.000 | 0.750 ± 0.000 | 0.676 ± 0.125 | 1.000 ± 0.000 |
| FedAvg | 0.698 ± 0.043 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.729 ± 0.036 | 0.559 ± 0.381 | 0.667 ± 0.289 |
| FedProx | 1.008 ± 0.137 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.708 ± 0.036 | 0.540 ± 0.394 | 0.667 ± 0.289 |
| FedXgbBagging | 1.224 ± 0.084 | 0.747 ± 0.047 | 40.017 ± 1.422 | 0.438 ± 0.108 | 0.192 ± 0.087 | 0.500 ± 0.000 |
| FedXgbCyclic | 1.316 ± 0.093 | 1.747 ± 0.052 | 43.591 ± 0.947 | 0.500 ± 0.108 | 0.270 ± 0.141 | 0.500 ± 0.000 |
| FedYogi | 0.717 ± 0.016 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.500 ± 0.331 | 0.609 ± 0.162 | 0.167 ± 0.289 |
| FedNova | 0.737 ± 0.049 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.729 ± 0.036 | 0.560 ± 0.383 | 0.667 ± 0.289 |
| Fed. autoencoder | 0.783 ± 0.008 | 0.318 ± 0.000 | 5.169 ± 0.000 | 0.812 ± 0.000 | 0.423 ± 0.124 | 1.000 ± 0.000 |
| FedTree\* | 11.098 ± 0.390 | 7.282 ± 0.000 | 91.713 ± 0.000 | 0.625 ± 0.000 | 0.227 ± 0.100 | 0.500 ± 0.000 |

### Whole departments · non-IID

| Method | Accuracy | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | 0.9974 ± 0.0000 | 0.594 ± 0.000 | 0.348 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 | 0.982 ± 0.000 | 0.00069 ± 0.00000 |
| MLP | 0.9692 ± 0.0047 | 0.062 ± 0.002 | 0.683 ± 0.115 | 0.114 ± 0.004 | 0.055 ± 0.002 | 0.941 ± 0.002 | 0.02995 ± 0.00508 |
| FedAvg | 0.9637 ± 0.0241 | 0.043 ± 0.008 | 0.495 ± 0.295 | 0.075 ± 0.013 | 0.033 ± 0.007 | 0.924 ± 0.012 | 0.03494 ± 0.02498 |
| FedProx | 0.9684 ± 0.0279 | 0.048 ± 0.032 | 0.363 ± 0.268 | 0.076 ± 0.037 | 0.035 ± 0.014 | 0.902 ± 0.023 | 0.02980 ± 0.02872 |
| FedXgbBagging | 0.9924 ± 0.0058 | 0.357 ± 0.524 | 0.157 ± 0.056 | 0.163 ± 0.157 | 0.120 ± 0.134 | 0.934 ± 0.025 | 0.00512 ± 0.00581 |
| FedXgbCyclic | 0.9976 ± 0.0005 | 0.673 ± 0.215 | 0.374 ± 0.193 | 0.462 ± 0.172 | 0.390 ± 0.223 | 0.970 ± 0.023 | 0.00056 ± 0.00045 |
| FedYogi | 0.9320 ± 0.0288 | 0.035 ± 0.018 | 0.710 ± 0.024 | 0.066 ± 0.032 | 0.032 ± 0.020 | 0.910 ± 0.023 | 0.06737 ± 0.02887 |
| FedNova | 0.9589 ± 0.0226 | 0.035 ± 0.009 | 0.499 ± 0.270 | 0.065 ± 0.018 | 0.030 ± 0.007 | 0.919 ± 0.011 | 0.03980 ± 0.02331 |
| Fed. autoencoder | 0.8903 ± 0.0012 | 0.010 ± 0.000 | 0.374 ± 0.006 | 0.019 ± 0.000 | 0.008 ± 0.000 | 0.791 ± 0.008 | 0.10818 ± 0.00122 |
| FedTree\* | 0.9969 ± 0.0003 | 0.446 ± 0.096 | 0.184 ± 0.050 | 0.253 ± 0.033 | 0.241 ± 0.052 | 0.951 ± 0.005 | 0.00074 ± 0.00043 |

| Method | Time (s) | Payload (MB) | Model (kB) | S1 recall | S2 recall | S3 recall |
|---|---:|---:|---:|---:|---:|---:|
| XGBoost | 5.327 ± 0.415 | 0.000 ± 0.000 | 45.567 ± 0.000 | 0.562 ± 0.000 | 0.332 ± 0.000 | 0.500 ± 0.000 |
| MLP | 0.632 ± 0.075 | 0.000 ± 0.000 | 7.037 ± 0.000 | 0.750 ± 0.000 | 0.676 ± 0.125 | 1.000 ± 0.000 |
| FedAvg | 0.704 ± 0.063 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.708 ± 0.036 | 0.479 ± 0.317 | 0.500 ± 0.000 |
| FedProx | 1.002 ± 0.084 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.500 ± 0.433 | 0.354 ± 0.273 | 0.333 ± 0.289 |
| FedXgbBagging | 1.306 ± 0.153 | 0.696 ± 0.053 | 38.675 ± 1.905 | 0.396 ± 0.289 | 0.139 ± 0.080 | 0.333 ± 0.289 |
| FedXgbCyclic | 1.196 ± 0.036 | 1.659 ± 0.099 | 40.905 ± 2.443 | 0.417 ± 0.201 | 0.370 ± 0.206 | 0.500 ± 0.000 |
| FedYogi | 0.717 ± 0.079 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.604 ± 0.144 | 0.723 ± 0.027 | 0.167 ± 0.289 |
| FedNova | 0.755 ± 0.140 | 0.517 ± 0.000 | 7.037 ± 0.000 | 0.729 ± 0.036 | 0.482 ± 0.292 | 0.500 ± 0.000 |
| Fed. autoencoder | 0.914 ± 0.168 | 0.318 ± 0.000 | 5.169 ± 0.000 | 0.812 ± 0.000 | 0.338 ± 0.007 | 1.000 ± 0.000 |
| FedTree\* | 10.094 ± 0.546 | 7.282 ± 0.000 | 91.713 ± 0.000 | 0.562 ± 0.062 | 0.155 ± 0.051 | 0.500 ± 0.000 |

## Figures

Each curve averages seed-specific interpolated coordinates. Areas in the tables are computed per fit before averaging. The lower PR panels use logarithmic precision to reveal low-precision tradeoffs. ROC uses logarithmic FPR. The dotted PR line is test prevalence. Convergence shows validation AP for the chosen rate by fraction of trees or epochs, with different vertical scales for trees and neural methods. Points and error bars show mean ± sample SD. Some neural classifiers share identical payloads. The comparison of communication costs is descriptive because native FedTree uses a different accounting method.

### Paired differences and account sensitivity

[Vector figure](figures/paired.svg)

### Precision–recall curves

[Vector figure](figures/precision-recall.svg)

![Precision–recall curves](figures/precision-recall.svg)

### Receiver operating characteristic curves

[Vector figure](figures/roc.svg)

![Receiver operating characteristic curves](figures/roc.svg)

### Validation convergence

[Vector figure](figures/validation.svg)

![Validation convergence](figures/validation.svg)

### Scenario-wise recall

[Vector figure](figures/scenarios.svg)

![Scenario-wise recall](figures/scenarios.svg)

### IID versus department performance

[Vector figure](figures/distribution.svg)

![IID versus department performance](figures/distribution.svg)

### Mean confusion matrices

[Vector figure](figures/matrices.svg)

![Mean confusion matrices](figures/matrices.svg)

### Communication volume

[Vector figure](figures/communication.svg)

![Communication volume](figures/communication.svg)

### F1 versus communication cost

[Vector figure](figures/tradeoff.svg)

![F1 versus communication cost](figures/tradeoff.svg)

## Reproduction

The source is branch commit 4de5398. Use the pinned environment, native scorer, local historical feature counts, original score files, daily shards and frozen checkpoints. The public aggregate CSVs support the comparison tables and paired seed calculations. Individual records and scores remain local. The analysis redirects the original audit to temporary storage, verifies the four published CSVs against recomputed data and writes only to this analysis directory. Do not run Python in optimized mode because the audit uses assertions.

```bash
python -m src.unified.diagnostics
python -m src.unified.uncertainty
python -m src.unified.plates
python -m pytest -q tests/test_diagnostics.py
```

No models were retrained. No hyperparameters, selected cutoffs, original tables, checkpoints or predictions were changed. The additional diagnostics are exploratory and must not be used to select deployment settings on this test period.
