# FLMAIDS integrated study

This report preserves the three-seed study. See the [final comparison](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/FINAL_COMPARISON.md) for the ten-seed transport extension and the separate 900-tree evidence.

[Reconciliation and balancing](RECONCILIATION.md) · [Model results](MODELS.md) · [Tests and limits](VALIDATION.md) · [Paper tables](paper.tex) · [Run instructions](../../README.md)

## Recommendation

Use persistent mutually authenticated hybrid TLS 1.3 between trusted sites and the aggregator. Resume via PSK with a new hybrid exchange on eligible reconnects. Keep employee risk decisions in the access service. Start with E5, which uses AES-256-GCM throughout and requires simulated step-up at high risk. E6 adds per-request record key derivation in tiers 2 and 3. It produced identical decisions with no demonstrated security-outcome advantage here. Prefer it if separate derived record keys are an explicit requirement. Neither policy establishes real identity assurance.

Use the 120-tree original bagging configuration for the budget-constrained parallel comparison. We restricted transport selection to the two 120-tree bagging variants on the same 48 features and ranked by validation EWMA average precision (94.15% vs 93.20% for the aligned Krish settings), breaking ties by validation balanced accuracy. Threshold-independent ranking avoids choosing an alert flood. The 900-tree blend is the higher-cost detection option. Neither model is a universal winner. Among the common F1-threshold results, centralized XGBoost achieved 96.41% F1 and would require pooling. Cyclic reached 97.30% balanced accuracy and 87.09% F1 with serial updates.

## Detection

[All 228 rows](models.csv) cover 19 models or variants × three seeds × two score types × two validation threshold rules. [Means and sample deviations](statistics.csv) and [paired differences](paired.csv) accompany the results. Krish's balanced procedure is primary. The aligned variant reached 98.476% balanced accuracy versus 98.465% for the original bagging parameters. The paired difference was 0.011 percentage points, with a 95% interval from −0.178 to +0.200. Both caught all positive days at that cutoff. Precision was only 8.73% and 8.70% respectively because about 3% of benign days triggered an alert. An always-benign detector would achieve 99.71% raw accuracy and 50% balanced accuracy.

At validation F1 cutoffs the original and Krish variants reached 89.20% and 85.71% F1, respectively. This illustrates why the balanced threshold alone is unsuitable for automatic denial. The 900-tree blend achieved 97.39% balanced accuracy and 92.69% F1 under that same rule. [Model access replay](model_access.csv) independently exercises each model with simulated E5 enforcement at its own EWMA F1 cutoff. Raw detection without AEE is in models.csv.

![Balanced-method results](detection.png)

The main neural controls use ten passes, one local epoch per round, 32/16 hidden widths, SGD at .05, batch 1024 and square-root training prevalence weighting for supervised losses. FedProx uses μ=.1, adaptive server optimizers use .01 and FedNova normalizes by step counts. These are matched implementations of the algorithm families, rather than exact duplicates of Krish's focal-loss models. Autoencoder trains on all local rows without labels. BenignAE filters training positives locally using known labels. Both use mean squared reconstruction error scaled by the validation maximum and clipped to [0,1]. FedTree uses native histogram training on five explicit party files. Communication for native FedTree counts histogram and node buffers, for the other simulators serialized payloads. Fit times exclude validation scoring outside the native trainer. The mixed implementations and different numbers of passes preclude treating their timing as a pure algorithm effect.

## L2 • protecting updates

[Matched transport and detector results](matched.csv) join by model and seed after checking exact prediction equality. The primary arms all carried 15.829 MB of model payload on average, over five clients and 24 rounds. Traffic includes application framing and TLS in both directions. Each 900-tree row sums six fits, with 180 rounds and fresh contexts between constituent models.

| Arm | Protocol | Training and redistribution, s ± SD | MB | Full / resumed handshakes per seed |
|---|---|---:|---:|---:|
| E0 | Laboratory plaintext | 1.673 ± .062 | 15.843 | 0 / 0 |
| E1 | X25519 + ECDSA | 1.605 ± .079 | 15.880 | 5 / 0 |
| E2 | ML-KEM-768 + ML-DSA-65 | 1.625 ± .135 | 16.026 | 5 / 0 |
| KEX | Hybrid exchange + ECDSA | 1.682 ± .055 | 15.892 | 5 / 0 |
| A1 | Full hybrid connection every round | 1.726 ± .143 | 19.661 | 120 / 0 |
| E3 / A2 | Persistent hybrid | 1.721 ± .137 | 16.026 | 5 / 0 |
| E4 / A3 | Resumed hybrid | 1.683 ± .094 | 17.707 | 5 / 115 |
| E5 | Persistent hybrid, fixed access cipher | 1.654 ± .131 | 16.026 | 5 / 0 |
| E6 | Persistent hybrid, adaptive record keys | 1.714 ± .060 | 16.026 | 5 / 0 |
| Blend | Persistent hybrid, 900 trees | 19.690 ± .316 | 135.647 | 30 / 0 |
| BlendPSK | Resumed hybrid, 900 trees | 18.231 ± .876 | 148.312 | 30 / 870 |

![Transport comparison](connections.png)
![Session evidence](sessions.png)

All protected arms use AES-256-GCM. Hybrid means X25519 + ML-KEM-768 with ML-DSA-65 authentication unless marked ECDSA. E1 → KEX changes the group and KEX → E3 changes certificate algorithms. E3, E5 and E6 have identical L2 semantics. Their separate wall times exclude L1 and any differences reflect run variability.

The A1 full server handshake averaged 3.690 ms and the E4 resumed handshake 0.680 ms. PSK saved 1.955 MB versus full reconnections but used 1.680 MB more than persistence. E4 minus A1 wall time was −43 ms (95% interval −178 to +92 ms). E4 minus E3 was −38 ms (−157 to +81 ms). The blend PSK difference was −1.46 s (−3.52 to +.60 s) and +12.67 MB. The blend resumption extension was run later, so ordering and load could confound it. We have no compelling evidence of a training speed advantage.

[Resource and handshake records](transport.csv) measure from local matrix construction through final model delivery, reconstruction and export. The coordinator process and certificate provisioning are outside the timer. CPU sums both processes relative to one core and RSS sums process samples every 20 ms, potentially counting shared pages twice. Wall time excludes feature generation, inference, threshold selection, service replay and human delay. No TCP/IP headers or control pipe bytes are included. Real loopback on one Apple M2 with thread-based sites and separate coordinator is distinct from a WAN test. Profiles ran in shuffled order within seeds, with two untimed warmup rounds for primary profiles. Some native baseline processing, tests and preparation overlapped timing. Reproduction runs sequentially to reduce contention.

[Standalone costs](components.csv) use 30 measured repetitions per seed after warmup, with the first fitted tree for payload operations. Mean AES-256-GCM encryption/decryption was 2.40/1.84 µs, ML-KEM-768 encapsulation/decapsulation 15.06/21.05 µs and ML-DSA-65 signing/verification 563.02/117.29 µs. These measurements do not isolate internal OpenSSL TLS operations and should never be added to wall time.

## L1 • employee access

The policy consumes one score per active day and one synthetic 4 KiB record. [Validation search](gate_validation.csv) tried α=.10, .25, .50, .75 and 1.0 with multipliers .9, 1 and 1.1 on validation F1 cutoffs. We minimized five times missed days plus false denials plus 0.1 times benign tier-3 assignments. These illustrative costs selected .75 and 1.0. Each account starts with empty EWMA state at each split. Max of calibrated current and smoothed risk preserves spikes. Remap the selected cutoff to 70/100 before applying 20, 45 and 70 boundaries. No threshold was selected from test labels.

| Service | Mean / p95 µs | Malicious denied / 244 | Benign denied | Benign prompts |
|---|---:|---:|---:|---:|
| Static release | 4.24 / 6.17 | 0 | 0 | 0 |
| Original contributor AEE | 15.34 / 15.79 | 213.33 | 22.00 | Unenforced |
| Prior eligibility gate | 5.08 / 7.01 | 213.33 | 17.00 | 1587.67 |
| Eligibility gate with new thresholds and cooldown | 5.06 / 7.01 | 213 | 19.67 | 882 |
| Revised, no approval reuse | 5.95 / 7.75 | 213 | 19.67 | 23 |
| E5 fixed AES-256 | 4.85 / 6.85 | 213 | 19.67 | 21 |
| E6 adaptive AES-256 | 4.84 / 6.75 | 213 | 19.67 | 21 |
| E6 AES-128 at tier 1 | 4.68 / 6.64 | 213 | 19.67 | 21 |
| E4 plus E5 access | 4.95 / 6.76 | 213 | 19.67 | 21 |

![Service ablations](gate.png)

[Service records](access.csv) include medians, p95, tier counts, false denials, missed days, enforcement and challenged-request costs. Measurements start at an available prediction. The old claim of ~83% savings concerned only a weighted crypto microbenchmark. The paired E6 minus E5 difference here was −0.009 µs (−0.472 to +0.455). Approval reuse across three calendar days for the same resource with no score escalation accounts for two fewer benign prompts versus no reuse. Most of the larger reduction comes from monitoring low-risk proxy flags instead of forcing step-up. This reduces authentication coverage. Prior versus E5 had 20.67 versus 13.33 malicious days reaching step-up, and false denials rose from 17 to 19.67. The service cannot infer actual entitlement from log history. Missing history fails closed in the revised policy. No real employee access was modified.

The [blend extension](blend_access.csv) uses the previously locked α=.75 and validation F2 cutoffs for seeds 17, 29 and 43 only. Persistent E5, E6 and resumed E5 all produced **99.02% balanced accuracy, 88.34% precision, 98.09% recall and 92.93% F1** at the denial decision, averaging 32 benign denials, 4.67 malicious days released and 43 benign challenges. The earlier proxy rule gave 1,576 benign prompts on these same seeds. This is a subset of the existing [ten-seed study](../security/TARGET.md), not independent confirmation. For detection-first research the blend merits follow-up. Its traffic and false denials are higher.

Error bars are sample SD over the three seeds. [Paired intervals](paired.csv) are descriptive two-sided t intervals with two degrees of freedom. All seeds share a single previously examined test window. No multiplicity adjustment, independent incident count or cross-organization generalization is implied.

Vector downloads include [detection](detection.pdf), [training and traffic](connections.pdf), [session counts](sessions.pdf) and [access](gate.pdf). The [LaTeX tables](paper.tex) give balanced-cutoff detection, F1-cutoff detection, transport and access in that order. B denotes benign. The Blend row in the access table uses the historical eligibility rule.
