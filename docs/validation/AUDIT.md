# Evidence and leakage audit

## Provenance

Base cbe1621 contained the original user study, unified code, tables and figures. The parallel follow-up and seven-site encryption work existed locally outside that commit. They are preserved separately on the validation branch. The initial inventory included 570 UBJ, 315 PT and 24 native model files across all experiments, including temporary trials. The audit targets published claims, not every discarded trial. One remote branch, main, existed at inspection. No independent teammate source was incorporated.

The original scan of the supplied CERT r4.2 archive and the detailed answer archive checks both digests. A fresh timed extraction took 152.82 s with overlapping audit activity. All 32,770,222 activity records were scanned. The rebuilt frame exactly matched 330,452 stored active account-days. Of 7,323 matched answer observables, 50 did not match the attributed insider account and are excluded from positive attribution. The resulting 966 positive days come from 70 of 1,000 accounts. This definition can miss use of a different account. Synthetic CERT behavior may be much easier to recognize than operational behavior.

## Audit results

The [original audit](../../src/unified/audit.py) verified all 108 candidate checkpoints and 54 selections and reproduced all four original public tables in scratch space. The [additional audit](../../src/validation/audit.py) reloaded 30 parallel study fits, 18 pooled/cyclic controls and 18 organizational checkpoints, including both budgets. It checked validation cutoffs, test labels and all applicable recorded detection metrics. Stored test scores were bit-identical where retained. Pooled/cyclic history controls retained models and metrics only. [Independent recomputation](verified.csv) includes balanced accuracy, class errors, scenarios and confusion counts. Historical timings and cryptography measurements are logs, not recoverable by prediction replay.

| Prior study | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Five departments, bagging, 120 | 99.937% | 90.91% | 87.43% | 88.91% |
| Five departments, cyclic, 120 | 99.916% | 86.34% | 84.43% | 85.36% |
| Seven units, bagging, 210 | 99.788% | 73.85% | 78.05% | 72.26% |

### What changed

The five-client studies use identical labels, rows, site assignments and seeds 17, 29 and 43. Original unweighted depth-3 bagging at nominal rate 0.2, 40 trees and eight rounds achieved 0.163 mean department F1. Parallel replay at that setting matched the original validation scores. At fixed 16 inputs and tree count, weight 5, rate 0.4 and depth 5 raised mean F1 to 0.543. At those same settings adding 32 historical features gave 0.643. Increasing to 120 trees and 24 rounds gave 0.889. The separate 0.656 history result at 40 trees used weight 20 and rate 0.3. The follow-up searched more configurations and selected by mean validation F1 across assignments instead of final AP. Each cutoff still maximized validation F1. Parallelism by itself does not explain the gain.

Cyclic rose from 0.462 at 16 inputs, depth 3, weight 1 and 40 steps to 0.794 at 48 inputs, depth 5, weight 5 and rate 0.4. At 120 steps it reached 0.854. Features and hyperparameters changed jointly in the first comparison. The contribution of each cannot be isolated. [Prior ablations](../daily/parallel/README.md) and [original diagnostics](../daily/analysis/README.md) are separate from the new benchmark.

### Boundaries and risks

* The feature whitelist contains five source totals, their five off-hour counts, logon, logoff, connect, disconnect, email size and attachments. No key, account, incident or organization enters the model. Ground truth is used for supervision and scoring. Calendar date orders rows. Current actions can include the malicious event itself. This is detection at close of day, not a forecast or prevention result.
* The additional 32 features are deviations of current log1p counts from each prior account mean and means of up to seven preceding active days. With no prior days the reference is zero. Independent shifted expanding and rolling calculations reproduced every account to 1e-6. Prefix features were unchanged when future rows were added. Prior unlabelled validation and test activity can legitimately inform later days in this online interpretation.
* A unique account and date is the unit. Keys are unique, split positions disjoint. Equal activity vectors can legitimately recur. All 1,000 accounts appear in training. The chronological task intentionally allows repeated people and campaigns. Behavioral fingerprints can encode identity indirectly. The disjoint-user experiment is a different robustness check.
* Scaling was verified against training-only log counts in both protocols. The chronological assignments use only training users and a pre-period directory. No future label balancing. The seven-site experiment used full-period ever-positive labels for stratification only. Its 700/100/200 users are disjoint but dates overlap. It cannot measure future-period generalization. Seed 43 had an empty unknown group and was replaced by 42 in that protocol.
* The old offline preparer pooled records to create shards, compute moments and score. New training consumes client matrices with common scaling derived from count, sum and sum of squares. The simulator still reads the complete archive and computes features within one process. Shared statistics, even counts, can reveal information. No physical separation, secure aggregation or raw-data-free provisioning has been demonstrated.
* Test cutoffs replay correctly and the new runner locks all fits before evaluation. No retrospective check can prove that analysts never saw past scores. This window has been examined repeatedly. All comparisons are exploratory and need a new independent period. The raw data audit found no label or future feature that necessitated invalidating the historical day-end metrics.
* The earlier pooled XGBoost helper rebuilt a training matrix every step. Some runs also overlapped other jobs. The previous elapsed-time ratios should not support a speed claim. The controlled benchmark reuses matrices and runs methods separately.
