# FLMAIDS | Final security comparison

**Choose A for transport, with a separate adaptive employee gate.** Keep authenticated hybrid TLS open between trusted departments and the server. Resume after an interruption. Fixed AES-256-GCM with risk-based access (E5) is the simpler employee policy. Adding tier-specific key derivation (B, E6) gave the same access outcomes. The study cannot establish a security advantage for either key policy.

[Speaking guide](docs/final/SPEAKING.md) · [Paper table](docs/final/paper.tex) · [Audit and reproduction](docs/final/PROTOCOL.md) · [Model estimates](docs/final/final_model_comparison.csv) · [Security estimates](docs/final/final_security_comparison.csv)

## What we predicted

CERT r4.2 supplied 330,452 active account-days, 966 malicious by same-account answer events. Train through October 2010 (209,182 / 565 positive), validate in November–December (37,241 / 157), test in 2011 (84,029 / 244). Accounts may recur. We checked the positive labels against the answers and reproduced the pre-test feature matrices without test rows or label columns. Always predicting benign achieves 99.710% accuracy and 50% balanced accuracy. We keep natural prevalence and average sensitivity and specificity.

Jai's earlier retrospective account task, Krish and Anurag's user-disjoint 62-feature, seven-site study and the current chronological study ask different questions. Krish's 96.41% bagging balanced accuracy used a validation specificity target. His 97.96% used a retrospective ROC maximum. Neither can be paired with precision at a different threshold. See [reconciliation](docs/final/PROTOCOL.md#reconciling-the-published-accuracy-numbers).

## Detection at the locked gate

Five department clients train in parallel. Each appends one tree per round through ordered server aggregation. The primary run uses 24 rounds, 48 current and prior activity features, depth 5, learning rate .08, positive weight 5 and full sampling. Validation F1 sets raw calibration. Risk is the maximum of today's calibrated score and the per-account EWMA (α=.75). The second validation cutoff maximizes F1 for 120 trees and F2 for the archived six-fit 900-tree blend. See [per-seed thresholds](docs/final/model_seeds.csv).

| Trees and source | n | Accuracy % | Balanced % | Precision % | Recall % | F1 % | PR-AUC | FPR % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 120 new | 10 | 99.920 ± .034 | 95.55 ± 2.86 | 84.41 ± 9.51 | 91.15 ± 5.74 | 87.14 ± 4.48 | .9570 ± .0154 | .054 ± .041 |
| 900 archived predictions rescored | 3 | 99.956 ± .019 | 99.02 ± .52 | 88.34 ± 4.49 | 98.09 ± 1.03 | 92.93 ± 2.90 | .9915 ± .0067 | .038 ± .017 |

![Detection](docs/final/accuracy.png)

Choose **120 trees for frequent training**. The 900-tree blend merits evaluation for less frequent training when missed days cost more. Its [historical transport](docs/team/transport.csv) took 19.690 s and 135.65 MB persistent, 18.231 s and 148.31 MB reconnecting. On the three shared seeds, balanced accuracy improved by 5.39 percentage points (95% interval −2.95 to +13.73). Features, ensemble and threshold objective also changed. The [broader historical ten-seed result](docs/security/target_test.csv) is 98.72% balanced accuracy. Do not generalize the three-seed 99.02% to every split.

## Newly measured transport

Both arms use X25519 + ML-KEM-768, mutual ML-DSA-65 authentication and TLS 1.3 AES-256-GCM. Each ran separately with identical departmental security. The employee policy is outside FL training. A and B timing differences here measure run variability. All 70 runs preserved serialized models and predictions within seed. Each reconnect trial confirmed five initial connections and 115 PSK resumptions with fresh hybrid exchange and no early data. Both peers checked all 2,300 resumptions.

| 120 trees, n=10 each | FL seconds ± SD | MB | Full ms | Resumed ms | TLS write / read CPU ms |
|---|---:|---:|---:|---:|---:|
| Plain loopback | 1.407 ± .080 | 16.332 | — | — | — |
| Classical TLS | 1.444 ± .058 | 16.370 | 1.48 | — | 12.59 / 18.63 |
| Static lattice TLS | 1.425 ± .067 | 16.516 | 3.04 | — | 12.50 / 18.54 |
| A persistent | 1.444 ± .091 | 16.516 | 3.30 | — | 12.42 / 18.63 |
| B persistent | 1.434 ± .079 | 16.516 | 3.65 | — | 12.58 / 18.83 |
| A reconnect | 1.450 ± .065 | 18.196 | 3.51 | .610 | 12.19 / 20.91 |
| B reconnect | 1.484 ± .112 | 18.196 | 3.52 | .601 | 12.00 / 20.83 |

Paired B minus A was −9.2 ms (95% interval −58.4 to +40.1) persistent and +33.8 ms (−51.2 to +118.8) reconnecting. Neither establishes a faster approach. Resumed handshakes were shorter than full handshakes, but reconnecting added 1.680 MB per run. Write/read CPU includes TLS record encryption/decryption and library and socket work. It cannot isolate cipher cost.

[Execution time](docs/final/execution.png) · [Communication overhead](docs/final/communication.png) · [Handshake latency](docs/final/handshake.png) · [Raw trial aggregates](docs/final/transport_seeds.csv)

## Newly measured employee replay

One simulated 4 KiB request per test day, with allow, monitor, step-up and deny tiers. Both policies use the same risk rules. B adds HKDF keys in tiers 2–3. A separate allow-all control removes enforcement. Values are means per test window, with latency per request.

| 120 trees | µs ± SD | Malicious denied / 244 | False denials | Benign challenges |
|---|---:|---:|---:|---:|
| Allow all | 10.95 ± .16 | 0 | 0 | 0 |
| A with E5 | 11.28 ± .15 | 222.4 | 45.4 | 48.6 |
| B with E6 | 11.55 ± .29 | 222.4 | 45.4 | 48.6 |

Paired latency difference +.267 µs (95% interval −.025 to +.559). The [separate 900-tree replay](docs/final/access_seeds.csv) denied 239.33 malicious requests with 32 false denials and 43 benign challenges under both policies. The measured benefit comes from enforcing access rules. The simulated verifier always approves step-up. No claim of real incident prevention follows.

## Scope

Means ± sample SD. Paired Student intervals use the same seed on both sides. Seeds 17, 29, 43, 59, 71, 83, 97, 107, 127 and 149 vary department assignments on one previously studied test window. The blend and sweep use the first three. These intervals describe seed variability. They do not establish independent deployment performance. Apple M2 loopback runs were serialized with a CPU precheck, but desktop services remained active. The server reads updates. No secure aggregation, live MFA, WAN or production attack evaluation was performed.

## Validation-only budget check

[Three new seed traces](docs/final/validation_sweep.csv) used the same 48 features and one 600-tree fit per seed. Mean balanced accuracy and cumulative local fit plus aggregation time were 93.29% at 1.45 s (120), 93.61% at 3.82 s (210), 94.14% at 7.38 s (300), 92.87% at 15.92 s (450) and 93.71% at 28.54 s (600). The best validation mean gained 0.85 percentage points at roughly five times the compute. These times exclude transport. No intermediate checkpoint was tested on 2011.

![Validation-only budget sweep](docs/final/budget.png)

Regression checks passed for 94 root tests including security and result consistency, five Krish workflow tests and four isolated hybrid tests. Deprecation warnings remain in Typer and the archived workflow.
