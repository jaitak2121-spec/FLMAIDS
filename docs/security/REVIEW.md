# Integration review of PR 1

[Original proposal](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) by anuragbraveboy-sudo, feat/fl-aee-allow-deny-workflow into main, reviewed at a0e3a650c8f3c792a4e2a893fb1af4b9fa369a0e. Git diff against main showed 34 files, 3,809 additions and four deletions. The source uses flmaids/aee.py. No aae.py exists. We fetched review/pr-1 and kept its history and submitted results separate. The benchmark is based on research-validation at 895ecea41e7b7221de489416a339300841b091a7.

## Retain and revise

* Retain the calibrated maximum of current risk and per-user causal EWMA, the four thresholds, and distinct logging of access and detection. [Adapted code](../../src/security/access.py) credits the contributor. The legacy engine is loaded from the reviewed checkout for the original policy control. Its local envelope is independent of our TLS layer.
* All five supplied tests passed. The archive-free verification path checks submitted aggregate tables. It cannot independently replay scores. Both in-process Flower strategies completed two-round smoke runs with 48 features. ClientProxy calls and one shared encryption object do not establish network isolation. The standalone training comparison iterates sites serially, wraps uploads, counts plain global downloads and includes validation. The new benchmark measures two-way authenticated transport, with clients fitting concurrently.
* The original tier 3 hands back a decryptable envelope without an MFA result. The original duplicate-delivery check changes associated data. Exact replay previously returned the same plaintext twice. Deleting a cached key and deriving it again with fixed salt and identity can restore the same key. Revocation is in memory and lacks a session deadline. A signed local token does not demonstrate notification delivery. The new simulator requires an expiring one-use mock approval, rejects repeated sequences and records local alerts. It cannot establish real MFA or zeroization.
* The submitted side-by-side encryption plot copies one metric series. Our controls actually executed both arms. We retain separate treatments for original activated encryption and revised release. The revised workflow avoids stacking two AEADs and a MAC. See [cost measurements](cascade.csv).
* There are three different thresholds in the PR. The F1 cutoff comes from validation. Its second operating point uses the validation benign 97th percentile. Its ROC maximum uses test outcomes. We exclude that oracle from deployment results. The final checkpoint in the standalone study is selected by raw validation AP, with cyclic restricted to cycle boundaries. Thus 56 trained steps can mean 42 selected trees.

## Protocol checks

The [earlier crosswalk](../validation/RECONCILIATION.md) compares splitting, sites, learning rates, depth, sampling, risk smoothing and timing. [Matched 48-feature runs](review.csv) replayed both PR trainers on the exact seven-site scenario-stratified split. Encrypted and unencrypted risk scores were identical. F1 was .4809 bagging and .5731 cyclic. Replaying the PR aggregation and continuation logic with the five original seed-17 shards, matched hyperparameters and 120 trees gave exactly the validated bagging validation predictions. This is one implementation check, not a multi-seed ranking.

The main study predicts future days and uses past-only history. The PR has a different question, unseen employees on overlapping dates. In addition, its [preprocessor](https://github.com/jaitak2121-spec/FLMAIDS/blob/a0e3a650c8f3c792a4e2a893fb1af4b9fa369a0e/flmaids/preprocess.py#L102-L118) defines the primary PC using all logons for each person before calculating daily other-PC counts. Later activity can change early-day features even though rolling deviations and EWMA are causal. Keep this as a retrospective experiment until the PC baseline uses only prior observations. Psychometrics, role, domain indicators and a different off-hours rule are also protocol differences.

## Full 62-feature replay

We rebuilt the contributor's frame from the supplied CERT r4.2 archive at seed 42. Its 1,000 users produced 330,452 active user-days with 966 positives. The counts agree with the submission across seven sites and three disjoint user groups (train 230,979/675 positive, validation 33,284/94, test 66,189/197). Dates overlap across sets. Matching counts cannot prove row or feature equality.

| AEE run | Selected / trained | Accuracy | F1 | AP | Balanced accuracy at separate cutoff | Insiders |
|---|---:|---:|---:|---:|---:|---:|
| Bagging submitted | 30/30 rounds | 99.8202% | .6704 | .7391 | .9641 | 13/14 |
| Bagging replay | 27/30 rounds | 99.8157% | .6514 | .7709 | .9695 | 12/14 |
| Cyclic submitted | 42/56 steps | 99.8519% | .7012 | .8028 | .9735 | 14/14 |
| Cyclic replay | 28/56 steps | 99.8081% | .6521 | .7062 | .9628 | 14/14 |

[Replay metrics](unseen.csv) show exact agreement within each local encrypted/plain pair. Bagging added seven trees per round and took 11.1 s with AEE (47.05 MB, 25.31 ms channel crypto). Cyclic added one per step and took 6.0 s (6.99 MB, 6.64 ms channel crypto). Different checkpoint choices are observable. The root cause of the score differences remains unresolved. Compare per-split feature digests, package versions and per-step validation scores before treating the submitted scores as reproduced.

The [original policy replay](unseen_policy.csv) estimates 82.83% and 80.08% lower crypto latency for bagging and cyclic respectively against the fixed heavy 4 KiB operation. These estimates exclude training and the full access workflow. They do not measure end-to-end savings.

## Balanced test on our chronological models

[Per-seed metrics](balance.csv) apply the contributor's actual risk and threshold functions to our frozen five-department models. We recomputed and matched all 20 saved prediction arrays. Each score uses either a validation F1 cutoff or the 97th percentile of benign validation scores. PR1 uses per-user causal EWMA with α=.25, reset separately for validation and test. No test-based cutoff optimization or retraining was performed.

| Model and score | Validation rule | Balanced accuracy ± seed SD | Sampled 1:1 accuracy | Full accuracy | Precision | Recall | F1 | Mean false alerts |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Bagging raw | F1 | 95.36 ± 2.53% | 95.36% | 99.917% | 83.91% | 90.78% | .8668 | 47.5 |
| Bagging PR1 | F1 | 95.38 ± 2.97% | 95.38% | 99.918% | 83.99% | 90.82% | .8674 | 46.7 |
| Bagging PR1 | 97% specificity | 98.37 ± 0.14% | 98.36% | 96.794% | 8.33% | 99.96% | .1538 | 2693.6 |
| Cyclic PR1 | F1 | 94.85 ± 4.35% | 94.85% | 99.919% | 85.60% | 89.75% | .8679 | 43.2 |
| Cyclic PR1 | 97% specificity | 98.41 ± 0.16% | 98.41% | 96.831% | 8.46% | 100% | .1560 | 2662.8 |

All metrics except sampled accuracy use all 84,029 days. We verified equal class weighting exactly equals balanced accuracy. For the sampled check we kept all 244 malicious days and drew 244 benign days without replacement per draw, repeating 1,000 times with RNG seed 42 and identical draws across methods. We sampled after scoring to preserve history. Means span ten model seeds on one test window. Repeated draws are a sensitivity check and provide no independent evidence of generalization. The specificity rule is unsuitable for automatic denial at this alert volume.
