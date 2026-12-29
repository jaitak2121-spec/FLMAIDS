# Five-department detection and lockout audit

[Paper supplement](companion.pdf) · [LaTeX tables](tables.tex) · [Corrections to the supplied paper](../../docs/application/CORRECTIONS.md) · [Source data](../../synthetic/departments/) · [Run the application](../../docs/application/README.md) · [All comparisons](../README.md)

**The new features improved F1 in all five paired runs for both models.** Bagging cut false alerts from 99.8 to 47.2 per run, while true detections increased from 85.2 to 87.8. Its balanced accuracy improved in three runs and fell in two. The application keeps Bagging because it trains in parallel. Cyclic has higher mean recall here, uses twice the trees and trains sequentially. The 0.19 percentage point F1 difference between the updated methods is small relative to seed variation.

## 1. Same simulated employees, same dates

Means across seeds 17, 29, 43, 59 and 71. Dispersion is sample SD across model seeds, in percentage points. Each run scores the same 22,094 active account-days, including 154 positives. These dates appeared in earlier studies. Scores refer to the validation-selected detector cutoff before the access policy.

| Model | Trees | Accuracy | Balanced accuracy | Precision | Recall | F1 | FPR | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original Bagging | 240 | 99.24% | 77.43 ± 1.03% | 46.70% | 55.32% | 50.44 ± 3.16% | 0.455% | .4522 | .9641 |
| With history, Bagging | 240 | 99.49% | 78.40 ± 2.79% | 65.82% | 57.01% | 60.70 ± 1.05% | 0.215% | .6480 | .9780 |
| Original Cyclic | 480 | 99.19% | 76.25 ± 2.72% | 44.84% | 52.99% | 48.04 ± 2.61% | 0.482% | .4382 | .9473 |
| With history, Cyclic | 480 | 99.45% | 80.44 ± 2.21% | 61.30% | 61.17% | 60.89 ± 2.93% | 0.281% | .6321 | .9672 |

[Original runs](../15_application/detection.csv) · [New runs](detection.csv) · [Means and SDs](summary.csv) · [120-tree comparison, neural and central controls](../15_application/README.md) · [Ten methods on CERT](../../docs/daily/analysis/all-methods.csv)

| Updated detector | Fit s | Test batch ms | Model kB | Upload + download MB |
|---|---:|---:|---:|---:|
| Bagging | 1.235 | 38.36 | 447.45 | 20.959 |
| Cyclic | 5.587 | 72.42 | 743.91 | 71.784 |

Decimal units. Offline fits exclude preprocessing, validation and TLS. Scoring includes loading the local models. Traffic excludes final redistribution. Timings reflect this host and workload.

![Synthetic test precision-recall, ROC, validation convergence and scenario recall](detection.png)

[Vector graphic](detection.pdf) · [Curve points](curves.csv) · [Validation prefixes](convergence.csv) · [Error counts](errors.csv). Thin lines show individual seeds. Legends show full-domain mean trapezoidal areas. Convergence uses actual tree prefixes after the first, every second Bagging round or tenth Cyclic step, and each component end. At each point we average predictions of completed components and the active prefix, then average validation areas over seeds. The horizontal axis is logarithmic. Scenario bars divide detected days by 57 copy, 43 send and 54 administrative incidents measured in days.

## 2. Why CERT and the simulation differ

The [frozen CERT blend](../../docs/security/target_test.csv) used 900 trees, ten assignments, causal smoothing and validation F2 selection. It averaged **98.72% balanced accuracy and 91.07% F1** with 244 positives among 84,029 days (0.290%). [99.10%](../../docs/blend/BALANCED.md) is retrospective. The synthetic detector has different signals, incident definitions, training budgets and validation F1 thresholds. Fewer than one in 140 synthetic test days is positive (0.697%). Predicting benign always scores 99.30% accuracy and zero F1. Imbalance hurts precision, but CERT is more imbalanced. The original synthetic PR-AUC of .4522 versus CERT .9880 also shows a ranking gap independent of the chosen cutoff. These experiments cannot isolate a single cause.

- The [generator](../../src/departments/generate.py) uses separate random streams for attendance, latent intent and observations. Starts occur at 2.3–3.6 per thousand eligible active days. An incident lasts 1–4 active days, possibly truncated at year end. A benign day has a 2.8% chance of similar bulk activity at 0.47 times the lognormal strength. Daily counts overlap by design. Intent, destination and permission cannot be read from those totals.
- [Regeneration](../../src/application/diagnostics.py) reproduced all five CSVs byte for byte. No missing entries or duplicate employee-days occurred. Logon and Logoff each equal half the logon total. Connect and Disconnect each equal half the device total. Thus four of 16 raw counts are redundant. Timestamps are day-end markers. The audit retains the original columns for comparability.
- January–August 2025 supplied 608 positives in 88,738 days. September–October supplied 179 in 22,884. November–December supplied 154 in 22,094. IT accounts for 30 of 54 test admin days. Sales accounts for 23 of 43 send days. IT and Operations together produced 87.8 of the original 99.8 mean false alerts. Small site denominators amplify variation.

| Site | Staff | Test days | Positive | Prevalence | Original → updated Bagging TP | Original → updated FP |
|---|---:|---:|---:|---:|---:|---:|
| HR | 48 | 1,913 | 12 | 0.627% | 3.0 → 6.0 | 0.8 → 0.4 |
| Finance | 72 | 2,930 | 17 | 0.580% | 11.0 → 7.4 | 5.2 → 3.0 |
| IT | 96 | 4,118 | 38 | 0.923% | 20.8 → 19.4 | 27.4 → 6.4 |
| Operations | 165 | 7,963 | 55 | 0.691% | 42.4 → 38.8 | 60.4 → 29.2 |
| Sales | 125 | 5,170 | 32 | 0.619% | 8.0 → 16.2 | 6.0 → 8.2 |

[All site and window distributions](profiles.csv). **First-day sensitivity declined.** Among 61 positive days without a preceding positive active day, Bagging caught 30.6 before and 21.0 after (50.16% → 34.43%). On 93 days following a positive day it caught 54.6 → 66.8 (58.71% → 71.83%). These groups use prior labels only for offline error analysis, including activity before November. Adjacent incidents can touch. The groups approximate starts and continuations.

### What changed

We added 28 [causal inputs](../../src/application/core.py) to the original 48 Bagging and 71 Cyclic inputs. For each employee, expected counts use the prior active-day mean scaled by the median current-to-prior workload ratio across file, web and email counts, with one added to each count. Attachments scale with email volume and after-hours counts with total events. For each of seven counts the model sees the residual divided by the square root of one plus expectation, its previous active-day value, their minimum and their sum. Missing history starts at zero. Features use completed days only. No label, scenario or identifier enters the feature matrix.

The [paired selection](validation.csv) retained component IDs, training budgets and validation F1 cutoff procedure. Seeds 211 and 223 compared original versus augmented inputs on the mean of validation F1 and balanced accuracy. Objectives rose .6585 → .6920 and .5869 → .6606. [Choices](lock.json) were fixed before test scoring. No test thresholds were searched. No source records were reweighted or relabeled in this comparison.

### Fresh population check

[One new simulation](replication.csv) used generator seed 20260702 instead of 20260701 after model selection. The 22,142 new test days include 159 positives. Account names are reused as local indices with new histories, never joined to the training population. Only the original population supplied training and validation. The [replay](../../src/application/replication.py) verifies model hashes and uses saved cutoffs unchanged.

| Frozen method | Original BA → history BA | Original F1 → history F1 |
|---|---:|---:|
| Bagging | 75.34% → 76.63% | 49.70% → 59.09% |
| Cyclic | 72.90% → 78.38% | 47.21% → 60.22% |

One additional draw supports the direction of the improvement within this simulator. It cannot establish generalization to real organizations.

## 3. Why benign employees stay blocked

[Policy replay](holds.csv) · [Daily EWMA tiers](temporal.csv) · [Implementation](../../src/application/demo.py). Each run begins with empty state. Risk is the maximum of the calibrated daily score and its causal EWMA (α = .25). A score of .70 or higher revokes the account key. Once revoked, every later request for that account is denied regardless of risk. A step-up holds only that request. No review or restoration occurs within the replay.

| Bagging, five-seed mean | Revoked accounts | Benign at first block | Direct benign tier 4 days | Additional benign days held | All benign days denied | Malicious days denied |
|---|---:|---:|---:|---:|---:|---:|
| Original | 118.4 | 77.4 | 101.8 | 2,641.4 | 2,743.2 | 104.4 |
| With history | 85.6 | 42.0 | 49.6 | 1,906.6 | 1,956.2 | 103.0 |

**97.5% of the remaining benign denials came from earlier holds.** Of the 1,906.6 carried days, 900.2 followed a benign first trigger. Others followed a malicious first trigger. Benign labels describe activity, not actual authorization. These are potential false lockouts. The original 2,978 total denials refers to three security seeds and includes malicious days. The table above uses all five detector seeds.

The demo now prints pending accounts, direct tier-4 days and carried blocks separately. Before deployment require independent identity and entitlement verification, administrator review, fresh keys and an audited recovery action. Do not release based on declining risk alone. The simulation has no such verifier. Revocation behavior remains unchanged.

![Daily tiers and local policy time](policy.png)

[Vector policy figure](policy.pdf). Left shows per-class shares before carryover. Right shows mean and sample SD for fixed and adaptive resource keys including held and denied decisions. No remote employee endpoint or human MFA delay is timed.

## 4. Complete application and security verification

[21 live runs](security.csv) · [Vector graphic](transport.pdf) · [Isolated AES measurements](aes.csv). For each of three seeds (17, 29, 43), seven connection modes delivered matching model-update transcripts, checkpoints, predictions and decision digests. Each fit exchanged 180 local updates and ten final deliveries. TLS counters include protocol overhead on localhost. No 0-RTT model updates. Employee processing is local.

| Mode | Full / resumed | Full ms | Resumed ms | FL s | Total s | Wire MB | Extra MB | Policy µs/day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Classical PSK | 5 / 185 | 1.197 | .587 | 1.309 | 1.617 | 23.591 | .416 | 3.47 |
| Lattice full | 190 / 0 | 2.526 | — | 1.365 | 1.675 | 29.226 | 6.052 | 3.39 |
| Hybrid full | 190 / 0 | 2.621 | — | 1.391 | 1.702 | 29.238 | 6.064 | 3.48 |
| Hybrid PSK | 5 / 185 | 2.655 | .742 | 1.318 | 1.633 | 26.076 | 2.902 | 3.46 |
| Hybrid PSK + AEE | 5 / 185 | 2.949 | .738 | 1.316 | 1.706 | 26.076 | 2.902 | 6.88 |
| Persistent hybrid | 5 / 0 | 2.904 | — | 1.271 | 1.618 | 23.391 | .217 | 3.44 |
| Hybrid recovery | 5 / 15 | 2.459 | .903 | 1.318 | 1.632 | 23.635 | .461 | 3.49 |

For the same reconnect schedule, hybrid PSK reduced extra traffic by 3.162 MB relative to full handshakes. Adaptive key handling added local processing at the same wire cost. Keep connections open where possible. Small timing differences are descriptive. Transcript equality verifies functional preservation within this trusted single-host setup. Independent AES-256-GCM trials averaged 30.06 µs encryption and 29.31 µs decryption per component, outside TLS.

![Measured handshake, overhead and delivery costs](transport.png)

The separate interactive seed-17 recovery run verified 5 full and 15 resumed connections, 23.56 MB, 99 true detections in 168 alerts, 21,871 correct benign days and 2,499 denials (171 direct, 2,328 carried). All five clients contributed 24 trees per component. See the [recovery rows](security.csv) and [hold counts](holds.csv). Timing varies across executions.

## 5. Reproduce

Follow the [environment setup](../../docs/application/README.md). Run from the repository root.

```bash
FLMAIDS_OUTPUT=results/16_audit bash scripts/demo.sh
bash scripts/reproduce_audit.sh
```

The first command runs the updated detector and checks its output against the frozen record. The second writes a new directory. The reproduction script covers the computational results. The [manuscript cross-check](table_iv.csv), narrative and [supplement layout](companion.tex) are editorial artifacts. For Overleaf use the standalone [tables](tables.tex) with the vector PDFs. The full supplement uses IEEEtran and XeLaTeX with Times New Roman.
