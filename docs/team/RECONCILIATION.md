# One dataset, two estimands

## Provenance and audit

Integration starts at f200ad9 (prior experiments, including 895ecea research validation). Merge 2910357 preserves main a918157, Anurag's a0e3a65 via PR 1 and f0d3082, Krish's 8db4e86 and the hybrid extension a918157. The main, validation and benchmark lines of development remain available. The two Krish directories are historical snapshots. All shared Python modules in the two snapshots were byte-identical. Relative to the root flmaids package the krish snapshot adds the downloader, neural implementations and Flower driver, and changes the experiment launcher. The shared tree, data, feature, access and metric code agrees. We therefore reuse the root contributor code for the historical run, the Flower/validation trainers for aligned work and a single OpenSSL binding for live sockets. Krish's hybrid code and tests require pqcrypto 1.0.0 in isolation. The older components use 0.3.4.

The historical ten-model run and curves remain in [daily](../daily/), controlled day and account experiments in [validation](../validation/REPORT.md), original policy in [aee](../aee/), and the 272 transport trials, 900-tree optimization, SLH-DSA, HQC, ML-KEM/ML-DSA variants, ChaCha, AES, risk-based site study and dual-AEAD component costs in [security](../security/REPORT.md). The previous [audit](../validation/AUDIT.md) and [replay](../security/REVIEW.md) remain useful. No new evidence supports a complete McEliece, KEMTLS or quantum-circuit transport. Old README claims below the new entry are historical.

## What was balanced?

Krish's [metrics](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/krish/flmaids/metrics.py) average sensitivity and specificity with equal class weights. Neither class is resampled. The square root of the training negatives-to-positives ratio weights positive XGBoost gradients. User stratification keeps scenario representation across subsets, not equal class counts. The separate [earlier 244 versus 244 check](../security/balance.csv) resampled benign test days after scoring. It is not the contributor's procedure. We use all test days and no resampling. Training-only benign filtering for BenignAE is the sole class exclusion.

| Choice | Krish and Anurag control | Aligned comparison |
|---|---|---|
| Data | Supplied CERT r4.2 and official answers, 330,452 active user-days, 966 positives | Same archive, five event streams, date and active account, at least one same-account keyed event, 330,452 days and 966 positives |
| Split | Seed 42 stratified by maximum scenario, 700/100/200 disjoint users, dates overlap | Train through Oct 2010, validate Nov–Dec 2010, test 2011. Accounts can recur. No repeated account-day |
| Days / positives | 230979/675, 33284/94, 66189/197 | 209182/565, 37241/157, 84029/244 |
| Features | 62 including LDAP, psychometrics, domains, hours and shifted deviations, train-fit scaler | 16 log-count features with training standardization, 16 deviations from past account means, 16 prior seven-active-day means. No identities, role, labels or answer metadata as predictors |
| Leakage | Primary PC uses all logons including future days. The ROC maximum uses test labels | Neither field nor test-selected thresholds enter aligned results. Per-account history is causal. Training transformation uses the trusted simulator's pooled training statistics |
| Clients | Six functional units plus unknown | Five groups of intact departments shuffled using 17,29,43. Same rows within each seed. Client workers receive only assigned training arrays |
| Bagging | 30 rounds × 7 sites, depth 6, .15/7 per tree, .8 row and column sampling, square-root weight, validation AP checkpoint | 24 × 5 fixed, Krish variant .15/5 with original sampling and weighting, original .4/5 depth 5 full sampling and weight 5. Common base score .5 and lambda 1 |
| Cyclic | Eight cycles of seven steps, .075, checkpoint at cycle end | Fixed 120 serial steps, .4 depth 5 weight 5 |
| Scoring | Max of calibrated today and causal EWMA α=.25. Benign validation 97th percentile cutoff for balanced accuracy, separate F1 threshold | Both cutoffs reported with complete matching metrics, with and without smoothing. No ROC oracle. AP is average precision, pr_auc is trapezoidal area |
| Timing | Serial iteration, repeated validation and application envelopes in contributor timing | Local fit timings exclude held-out evaluation, include aggregation. Native FedTree includes native parsing, excludes export of party text. Transport timing and service latency measured separately |

All methods use the same target and test population. The richer model extensions intentionally vary features and budgets. See [feature details](../security/TARGET.md). No primary PC, supplied label, keylogger or leak keyword from the private contributor frame enters those variants. Within each seed the 900-tree blend averages the original and five fitted probabilities. It costs 180 five-client rounds across six independent ensembles. Its common-cutoff results must be distinguished from the historical ten-seed optimized F2 rule.

## Independent reproduction

We ran the contributor control before changing the training workflow. [Plain and AEE replay](reference.csv) recovered identical prediction vectors within each pair. The [hybrid simulation](application.csv) independently returned the same rounded scores. The counts match the submission. The submitted and local checkpoints differ.

| Model | Submitted BA / AP / F1 | Local BA / AP / F1 | Submitted → replay checkpoint |
|---|---|---|---|
| Bagging | 96.41% / .7391 / .6704 | 96.95% / .7709 / .6514 | round 30 → 27 |
| Cyclic | 97.35% / .8028 / .7012 | 96.28% / .7062 / .6521 | step 42 → 28 |

Here alone BA and F1 represent different cutoffs. The original 97.96% and 97.83% ROC maxima are retrospective. [Earlier crosswalk](../validation/RECONCILIATION.md) gives same-cutoff confusion counts and split checks. The contributors' original per-row matrices, checkpoint traces and exact runtime are insufficient to isolate the remaining discrepancy. Dataset version alone cannot explain it. No score was adjusted to match.

## Security interpretation

The [hybrid prototype](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/hybrid_krish/flmaids/hybrid_pqtls.py) performs signature and key operations in memory and counts later envelope uses as PSK resumptions. It has no TLS session negotiation. Its 203 and 49 subsequent operations and estimated 99.58% saving are not TLS evidence. The replay retains the contributor's labels for provenance only. No model updates were sent as TLS early data.

The [original four-tier table](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/krish/docs/aee/table4_aee_latency_org.csv) reports 83.07% and 83.88% savings. The [replay](reference_policy.csv) estimates 83.09% and 80.56%. This is one minus a tier-frequency-weighted component latency divided by always running Tier 3 (AES-256-GCM, ChaCha20-Poly1305 and HMAC-SHA512 on a 4 KiB request). It excludes network training, real MFA, and human review. [Separate component trial](../security/cascade.csv) and the new full service replays answer different questions.
