# FLMAIDS final review

[Two-page paper supplement](review.pdf) · [LaTeX tables](tables.tex) · [Manuscript edits](../../docs/application/CORRECTIONS.md) · [Application](../../docs/application/README.md) · [Client files](../../synthetic/departments/) · [Complete research index](../README.md)

## Detector decision

**Keep FedXgbBagging for parallel operation.** With 900 trees each on CERT, Cyclic averaged 98.75% balanced accuracy and 91.29% F1 versus 98.72% and 91.07% for Bagging. The paired F1 difference (Bagging minus Cyclic) was −0.21 percentage points, with a 95% interval of −1.99 to +1.56. Bagging used 13.32 s and 130.53 MB per fit versus 31.06 s and 207.50 MB. On the independent clients, Bagging had higher mean recall and Cyclic had higher precision.

Bagging was faster and used less payload in every CERT pair. Cyclic led on CERT F1 in six of ten pairs. On the clients Bagging led on F1 in three of five. Neither paired F1 interval excludes zero. These are comparisons of observed performance, without a formal equivalence test. Choose Cyclic for further evaluation if reducing false alarms outweighs latency and parallel training. The 900-tree model is the CERT research reference, while the live application uses the separate 240-tree client model. Neither method reached 97% balanced accuracy on synthetic clients.

![Detection, training time and communication volume with sample standard deviations](comparison.png)

[Vector comparison](comparison.pdf) · [CERT runs](cert.csv) · [Client runs](detection.csv) · [Means and sample SDs](summary.csv) · [Paired differences](paired.csv)

BA, precision, recall and F1 are percentages, shown as mean ± sample SD. Costs use decimal units.

| Study | Accuracy | BA | Precision | Recall | F1 | FPR | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| CERT Bagging | 99.942% | 98.72 ± 1.07 | 86.01 ± 9.29 | 97.50 ± 2.16 | 91.07 ± 5.07 | 0.051% | 0.9880 | 0.999958 |
| CERT Cyclic | 99.944% | 98.75 ± 1.21 | 86.14 ± 7.78 | 97.54 ± 2.42 | 91.29 ± 4.75 | 0.049% | 0.9871 | 0.999950 |
| Clients Bagging | 99.464% | 79.94 ± 1.95 | 62.19 ± 3.34 | 60.13 ± 3.94 | 60.98 ± 0.89 | 0.260% | 0.6530 | 0.9788 |
| Clients Cyclic | 99.490% | 77.11 ± 4.57 | 67.91 ± 7.54 | 54.42 ± 9.22 | 59.54 ± 4.08 | 0.193% | 0.6369 | 0.9690 |

| Study | Trees | Fit s | Payload MB | Model kB |
|---|---:|---:|---:|---:|
| CERT Bagging | 900 | 13.32 ± 1.39 | 130.53 ± 10.34 | 1267.17 ± 66.87 |
| CERT Cyclic | 900 | 31.06 ± 1.46 | 207.50 ± 11.51 | 1274.01 ± 67.64 |
| Clients Bagging | 240 | 1.53 ± 0.11 | 20.88 ± 0.06 | 444.77 ± 2.20 |
| Clients Cyclic | 480 | 6.51 ± 0.28 | 71.75 ± 0.49 | 741.76 ± 3.55 |

| Bagging minus Cyclic | Metric | Mean difference | 95% paired interval |
|---|---|---:|---:|
| CERT | BA, pp | -0.02 | [-1.00, +0.96] |
| CERT | F1, pp | -0.21 | [-1.99, +1.56] |
| CERT | Training, s | -17.74 | [-18.85, -16.63] |
| CERT | Payload, MB | -76.97 | [-77.98, -75.96] |
| Clients | BA, pp | +2.82 | [-2.30, +7.95] |
| Clients | F1, pp | +1.44 | [-4.26, +7.14] |
| Clients | Training, s | -4.99 | [-5.23, -4.74] |
| Clients | Payload, MB | -50.87 | [-51.48, -50.27] |

Differences use unrounded seed values. The plots show mean ± sample SD. Paired intervals use the two-sided Student t critical value times the sample SD of within-seed differences divided by the square root of the number of seeds. Positive differences favor the first method for higher-is-better metrics. Seeds repeat the same evaluation population. Intervals describe sensitivity to assignment or model randomness, without population sampling or multiple-comparison adjustment.

**CERT r4.2.** Both methods used 209,182 training days before November 2010, 37,241 validation days in November–December and 84,029 test days in 2011, of which 244 were malicious. Five department clients, ten matched assignments and the same six feature configurations from the [locked blend](../../docs/security/TARGET.md) gave each strategy 900 trees, 180 training exposures per row and effective shrinkage .08 per tree. Bagging fitted five concurrent deltas per round. Cyclic passed the updated model sequentially, with one client per step. Each ensemble averaged six probabilities and calibrated them at its own validation F1 threshold. Both used the maximum of current calibrated risk and causal EWMA (α=.75), reset at each evaluation window, and a validation F2 cutoff. The historical blend search favored Bagging. The sequential counterpart inherits this recipe and has no separate claim of global optimality. [Code and replay assertions](../../src/application/cert_comparison.py). The [99.10% alternative](../../docs/blend/BALANCED.md) remains retrospective.

**Independent clients.** Five simulated sites supplied 88,738 training days, 22,884 validation days and 22,094 test days (154 malicious). These are employee-days, with identifiers used to group history. The fixed ensembles have 240 trees in 36 Bagging rounds and 480 trees in 360 Cyclic steps. The [original 120-tree control](../15_application/matched.csv) is the equal-budget synthetic comparison. Client test scores here use a raw validation F1 cutoff before policy smoothing. Neither cross-dataset differences nor the unequal synthetic budgets isolate algorithm effects.

**Cost boundaries.** Fit excludes validation prediction, threshold selection, feature creation and TLS. The CERT trainer includes local matrix construction. The synthetic trainer receives prepared matrices. Payload counts uploads plus downloads before final deployment. CERT Bagging propagates JSON and Cyclic returns UBJ, so encoding also affects traffic. Both client methods use UBJ. Final checkpoint size uses UBJ for both studies. Times are descriptive wall times on a shared macOS CPU. Some offline and application jobs overlapped. Compare strategies within a study. Do not add secured wall time to offline fit time.

## One feature check

[Validation pairs](validation.csv) · [Fixed components](lock.json) · [Earlier feature audit](../16_audit/README.md) · [New curve points](curves.csv) · [Vector curves](curves.pdf)

![Independent-client PR and ROC curves](curves.png)

Each trace is one model seed. The legend reports the mean full-domain trapezoidal area. The ROC view stops at .25 FPR. First positive days are positive employee-days whose preceding active day was benign or absent. Labels define this subgroup only after scoring.

- The established model uses workload-adjusted residuals and prior-day history. We added 13 features. For five activity counts, their off-hours counts and attachments, subtract the prior employee mean of log(1 + count) and divide by the square root of prior variance plus .1. Set deviations to zero before seven previous active days. Add the maximum and mean positive part of the eleven deviations. No labels, scenarios, timestamps or employee IDs enter these predictors.
- With seeds 211 and 223, keep the extension only if average validation F1 increases without a decrease in mean balanced accuracy or first-positive-day recall. Both passed. Bagging F1 rose 61.13% → 61.19%, Cyclic 58.03% → 59.67%. Each final seed recalibrated on validation. No test data was used to choose the setting.
- With seeds 17, 29, 43, 59 and 71, Bagging moved from 78.40% to 79.94% balanced accuracy and 60.70% to 60.98% F1. First-day recall moved from 34.43% to 36.07% on 61 days. Cyclic fell from 80.44% to 77.11% balanced accuracy and from 60.89% to 59.54% F1. The paired F1 changes were +0.28 points (95% interval −0.97 to +1.52) and −1.36 points (−6.00 to +3.28), respectively. Neither establishes a repeatable gain. We report both locked choices without substituting the better test result. The previous [fresh draw](../16_audit/replication.csv) evaluated the earlier models only. The current test dates have appeared in prior studies.

## Secure application and session recovery

[All 21 runs and paired access decisions](reviewed_security.csv) · [Security tables](security.tex) · [Vector costs](security.pdf) · [Vector recovery](recovery.pdf)

![Matched application cost by connection mode](security.png)

| Connection mode | Full / resumed | Full ms | Resumed ms | FL s | Wire MB | Extra MB | Local µs |
|---|---:|---:|---:|---:|---:|---:|---:|
| Classical PSK | 5 / 185 | 1.392 | 0.869 | 1.694 | 23.491 | 0.416 | 5.98 |
| Lattice full | 190 / 0 | 4.097 | — | 1.846 | 29.126 | 6.052 | 6.04 |
| Hybrid full | 190 / 0 | 4.739 | — | 2.009 | 29.138 | 6.064 | 6.00 |
| Hybrid PSK | 5 / 185 | 5.083 | 1.034 | 1.692 | 25.976 | 2.902 | 6.02 |
| Hybrid PSK + AEE | 5 / 185 | 6.046 | 1.155 | 1.793 | 25.976 | 2.902 | 11.46 |
| Persistent | 5 / 0 | 3.696 | — | 1.667 | 23.291 | 0.216 | 6.50 |
| Recovery | 5 / 15 | 4.760 | 1.278 | 1.712 | 23.535 | 0.461 | 6.58 |

The 240-tree Bagging application sent 180 local updates and ten final component deliveries over authenticated loopback sockets. Each of three seeds ran seven modes in shuffled order. Across modes, per-seed model digests, prediction digests, transcripts and decision sequences matched. Full and resumed times are means per handshake. Hybrid connections use X25519 + ML-KEM-768, ML-DSA-65 authentication and AES-256-GCM. PSK reuse is verified after completed handshakes, with early data disabled. The employee review signatures are separate local test fixtures.

Persistent links had the lowest overhead. When reconnecting at every exchange, PSK reduced extra bytes from 6.064 MB to 2.902 MB. The adaptive arm used the same PSK schedule and changed local encryption only. Its policy time averaged 11.46 µs versus 6.02 µs for fixed keys with identical decisions. Local time includes blocked requests and simulated approval processing, with no human response delay. The FL timer includes redistribution. Total time starts before local preprocessing and includes integrity checks and local decisions, excluding credential generation and the second counterfactual replay.

![Same model scores with and without review evidence](recovery.png)

**Why the old lockout persisted.** Tier 4 destroyed the current session and every later request stayed blocked. The new [session gate](../../src/application/recovery.py) keeps the block unless all checks pass. Another Tier 4 resets the wait. Only a Tier 1 event at least 24 hours after the last Tier 4 can request recovery. The service requires two independently signed responses to the same one-time challenge, covering identity and MFA, plus administrative review and entitlement. Responses bind role, employee, resource, incident, issue time and nonce. A missing, stale, replayed or invalid response cannot restore access. Success creates a new key. Session keys expire after seven days. Tier 3 withholds data and clears the active session. Recovery never resets the risk history.

| Mean per replay, three seeds | No approvals | All eligible reviews approved |
|---|---:|---:|
| Restorations / accounts still blocked at end | 0 / 96.0 | 100.3 / 6.3 |
| Benign direct denials | 61.7 | 61.7 |
| Benign days blocked by prior holds | 2,125.3 | 144.3 |
| Malicious direct denials | 94.7 | 94.7 |
| Malicious days blocked by prior holds | 13.7 | 9.0 |
| Malicious days granted access | 34.7 | 38.3 |

These are paired outcomes for seeds 17, 29 and 43. Each seed counts once, since transport modes share decisions. Restorations count transitions and may exceed the number of distinct accounts. No-proof decision digests matched the old policy. Simulated review reduced benign carryover by 93.21% but granted access on 11 additional malicious days across three runs. Labels are attached after decisions. A benign activity day does not prove resource entitlement. **Use explicit review, never automatic release.** The two scenarios bound workflow behavior under these assumptions. Neither estimates real administrator accuracy. The gate is in memory, for one resource and serial local events. Production needs durable holds, a trusted identity provider and an independent review service. No distributed deployment, formal security or real user recovery is claimed.

## Demonstration record

Run `bash scripts/final_demo.sh` for missing proofs or `bash scripts/final_demo.sh simulated` for the explicit simulation. We ran both at seed 17. HR, Finance, IT, Operations and Sales trained on 7,732, 11,781, 16,705, 31,813 and 20,707 local rows. Each contributed 24 trees per component. Both runs verified five full handshakes, 15 resumed connections, 23.46 MB on the wire, 140 alerts and 89 true positives. Denied days changed from 2,256 to 291 with 93 restorations. All 142 direct denials remained in force on their trigger day.

[Environment and original runs](../../docs/application/README.md) · [Recovery tests](../../tests/test_final_review.py). To repeat in an isolated directory use `bash scripts/reproduce_review.sh`. This recomputes the client study and uses the published CERT CSV. With local CERT inputs, original locked artifacts and contributor features installed, add `--with-cert` to repeat the matched CERT fits. Only aggregates and digests are published.
