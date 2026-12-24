# Same CERT release, different experiments

[PR 1](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) at a0e3a65 is an independent proposal. Its [summary](https://github.com/jaitak2121-spec/FLMAIDS/blob/a0e3a650c8f3c792a4e2a893fb1af4b9fa369a0e/docs/aee/summary_org.json) is contributor-reported. No PR source, submitted predictions or figures are incorporated into the main benchmark.

## What matches

Using the supplied archive, grouping by each user's maximum scenario, stratifying 20% out for test and 12.5% of the remainder for validation with seed 42 reproduced train 230,979/675, validation 33,284/94 and test 66,189/197 (days/positive). All seven [training profiles](bridge_clients.csv) matched by users, days and positives. Restricting answer actors to the set of insiders versus requiring the scenario owner produced zero differences in positive account-day keys on this archive. This does not prove identity of private feature matrices or split manifests.

## What changes

| Choice | Chronological primary | PR proposal |
|---|---|---|
| Target | Future days of monitored accounts | Unseen accounts with overlapping dates |
| Sites | Five shuffled department groups | Six functional units plus unknown |
| Features | 48 activity and prior-history values | Reported 62 including domains, role, psychometrics and shifted 14-day deviations |
| Logistic trees | Depth 5, weight 5, full sampling, nominal .4 | Depth 6, square-root imbalance, .8 row and column sampling, .15/7 bagging and .075 cyclic |
| Checkpoint | Fixed 120 trees each | 210 bagged trees and up to 56 cyclic steps, validation AP selected 30 rounds and 42 steps |
| Decision | Raw scores, validation F1 | Piecewise scaling and max of current risk and causal EWMA, α=.25 |
| Time | Concurrent bagging, validation excluded | Serial site loop with repeated validation and channel processing |

The [submitted evaluator](https://github.com/jaitak2121-spec/FLMAIDS/blob/a0e3a650c8f3c792a4e2a893fb1af4b9fa369a0e/flmaids/metrics.py) calls average precision PR-AUC. Compare it with our AP column. It reports three operating points. The validation 97th percentile of benign scores gives one cutoff. F1 maximization gives a second. Maximizing balanced accuracy along the test ROC is an exploratory upper bound. Do not use that maximum for deployment.

At the validation F1 cutoffs the PR counts imply the following. Insiders caught requires only one positive day per affected account.

| Submission | TP | FP | FN | TN | Accuracy | Balanced accuracy | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Bagging | 121 | 43 | 76 | 65,949 | 99.820% | 80.68% | 61.42% | .6704 |
| Cyclic | 115 | 16 | 82 | 65,976 | 99.852% | 79.18% | 58.38% | .7012 |

Cyclic can therefore identify 14/14 insiders and still miss 82 days. Its 97.35% balanced accuracy belongs to a different cutoff. The low false-positive rate in the F1 row cannot be attached to that result.

## Controlled check

[Independent code](../../src/validation/bridge.py) holds the reconstructed split fixed and uses our 48-feature seven-site trainer. [All 16 operating points](bridge.csv) include raw and calibrated causal EWMA scores. With 210 bagged trees F1 goes from .6066 to .6144 using smoothing and validation F1 thresholds. On the **same** smoothed scores the validation specificity rule raises balanced accuracy from 74.86% to 96.03%, while false alarms rise from 24 to 5,246 and F1 falls to .0699. Validation specificity need not transfer to unseen users. Cyclic at 56 steps reached .1873 F1 on this split. These are single-seed stress tests. No tuning followed them.

The historical [seven-client study](../daily/org_aee/README.md) stratified on binary ever-positive status. Its seed 42 had 196 positive test days. Equal seeds alone cannot align different stratifiers. The [unencrypted replay](channel_control.csv) found zero score changes across all 12 paired checkpoints of that study.

## Joint evaluation plan

Keep chronological deployment and account-disjoint generalization as separate tables. Share private split fingerprints, feature manifests, validation rules, version and seed lists. Cross both feature sets with both trainers. Use equal 56 and 210 tree budgets at seven sites, repeat at least five seeds and keep unfiltered and smoothed scores. Publish one confusion matrix and all associated metrics per threshold. Separately time validation, client computation, transport and policy processing on the same hardware. Reserve a fresh period for final confirmation.
