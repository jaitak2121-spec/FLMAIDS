# FLMAIDS parallel training follow-up

**For five sites that must train independently from a shared model and send updates back for aggregation, advance the 120-tree history-aware FedXgbBagging model to further validation.** It detected an average of 213.3 of 244 malicious days while generating 22 false alarms on the department split. The original model caught 38.3 and generated 429. Both use five client updates per aggregation.

[All methods and metrics](table.md) · [Machine-readable summary](all_metrics.csv) · [Bagging runs](runs.csv) · [Validation search](validation.csv) · [FedTree](fedtree.csv) · [Cyclic and pooled controls](references.csv) · [Paired resampling](paired.csv) · [First-day checks](early.csv)

![Performance comparison across seeds](comparison.png)

## What changed

Each client receives the same current ensemble, loads only its verified shard and fits one residual tree using XGBoost. The Flower FedXgbBagging server appends the five trees in client order after collecting every reply. The next round starts from the new global ensemble. Five worker threads synchronized at a barrier for each round. Five distinct worker IDs were checked per round. All five training intervals overlapped in 1,053 of 1,056 search rounds. Three rounds had a small scheduling gap. This simulates concurrent local training on a single host. The trusted offline preparer can access all records. There is no network isolation or formal privacy guarantee.

The [original split and labels](../../DAILY_PROTOCOL.md) were retained. Training ends on 31 October 2010. Validation covers November–December 2010. The test period spans 1 January–17 May 2011, with 84,029 active user-days, 83,785 benign and 244 malicious. User and department manifests are unchanged for seeds 17, 29 and 43. Both model selection and per-fit thresholds use validation data. Each day is scored at close. Earlier unlabelled activity from the same test period can inform later days. Account identifiers group records but never enter the model.

The original 16 standardized daily features remain. The history model adds 32 features derived from log1p counts. For each of 16 inputs it adds today's deviation from the prior account mean and the mean of up to seven previous active days. Empty histories use zero for both prior means. All 330,452 rows were checked against independent account-by-account shifted expanding and rolling calculations. Test days did not affect training or validation features. All 30 training shards matched their original client membership, features and labels.

## Selection and ablations

The search used 48 fits, eight configurations across six matched split and seed combinations. The original 0.2-rate baseline was replayed for eight rounds. Its validation predictions exactly matched saved checkpoints. The other seven fits per combination ran 24 rounds with checkpoints at 40, 80 and 120 trees. The history arm was introduced after examining the original-feature validation search, before evaluating the new test predictions.

| Row in the table | Inputs | Trees | Rounds | Depth | Nominal rate | Positive weight |
|---|---:|---:|---:|---:|---:|---:|
| Original FedXgbBagging | 16 | 40 | 8 | 3 | 0.2 | 1 |
| Tuned 16 / 40 | 16 | 40 | 8 | 5 | 0.4 | 5 |
| Tuned 16 / 120 | 16 | 120 | 24 | 7 | 0.3 | 5 |
| History 48 / 40 | 48 | 40 | 8 | 5 | 0.3 | 20 |
| History 48 / 40 paired | 48 | 40 | 8 | 5 | 0.4 | 5 |
| History 48 / 120 | 48 | 120 | 24 | 5 | 0.4 | 5 |

Local bagging shrinkage is the nominal rate divided by five. For each feature set, choose a common configuration separately at 40 and at 80–120 trees by mean validation F1 across both distributions and all three seeds, breaking ties by recall then AP. Each model uses its own validation F1-maximizing cutoff, favoring the lowest on ties. The original study selected rates by final validation AP. This follow-up changed both the tuning effort and the selection objective. The paired 40-tree history row is a fixed additional comparison against tuned 16 / 40 at identical hyperparameters. Department mean F1 rose from 0.543 to 0.643 in this feature-only comparison. Moving from that paired history model to 120 trees raised it to 0.889.

## Trade-offs

The 120-tree history model averages 14.68 MB of counted model arrays per department fit versus 0.696 MB originally. At 40 trees, the validation-selected history model averaged 1.61 MB, recall 70.22% and F1 0.656. The larger model is appropriate when missed detections matter more than payload. Timings exclude validation and history preparation and depend on host contention. Model payload excludes network and security overhead. See runs.csv for per-seed file sizes, training times and bytes.

## Interpreting the controls

The additional 48-feature controls were specified after the bagging comparison and use a fixed nominal rate of 0.4, depth five, weight five, and 40 and 120 tree prefixes. Each prefix receives a validation-selected threshold. Centralized and cyclic XGBoost use positive loss weighting. The native horizontal FedTree adapter repeats each positive row five times locally. Replication can affect histogram cuts and differs from loss weighting. FedTree uses an in-memory byte estimate, including 600 level exchanges for 120 trees. Only full-budget FedTree time and volume are recorded. FedTree coordinates intermediate split statistics. Cyclic extends one model sequentially. Neither implements independent simultaneous tree updates followed by server aggregation. Original methods retain their original 16 inputs and budgets. The controls do not establish algorithm superiority under equal search effort.

With the same 48 inputs and 120 trees, pooled XGBoost caught 235 positive days and raised eight false alarms. Its 0.965 F1 exceeds the candidate's 0.889. Pooled fitting requires central access to all training records. On department clients, cyclic reached 0.854 mean F1 and 0.900 PR-AUC. History bagging had higher F1 in seeds 29 and 43, while cyclic led in seed 17. With random users, cyclic had slightly higher accuracy and fewer false alarms, while bagging had higher mean recall and F1. The methods are sensitive to assignment. Three seeds on one period do not support a universal ranking.

At 120 trees, horizontal FedTree reached 99.837% accuracy, 53.69% recall and 0.656 F1 on department clients. It averaged 24 false positives versus 22 for parallel bagging. With random clients, FedTree produced only 12 false positives versus 78 for bagging, but its recall was 52.60% versus 84.29%. If review capacity dominates under random assignment, this trade-off warrants further study.

## Limits for publication

The history model averaged 99.937% department accuracy. Always predicting benign achieves 99.710% and zero recall. Report precision, recall, F1 and PR-AUC alongside accuracy. The change in mean department F1 over original bagging was +0.726. The middle 95% of 10,000 paired account bootstrap differences was +0.583 to +0.821, conditional on these fitted models and dates. Across seeds the improved model caught 11, 12 and 12 first positive days among the 14 accounts whose first recorded malicious day occurred during testing. This is same-day detection, with no advance warning demonstrated.

The test window is shared with past studies and has already been inspected. These results are exploratory. A fresh period or independent release is needed before a confirmatory claim. Only 18 accounts contribute positive test days. Scenarios 1, 2 and 3 have 16, 226 and 2 positives. Department history bagging recall was 68.75%, 89.23% and 33.33% respectively. The last figure covers only one person. At 120 trees the model still missed about 31 malicious days on average. AEE integration, decision policy, transport security and multi-host testing remain pending.

## Reproduce locally

Use the existing trusted daily benchmark artifacts, including all original bagging checkpoints, partition manifests, the sorted daily frame and the pinned native FedTree build. Use a fresh follow-up output folder for reruns. The original results under results/daily are read-only inputs. Run from the repository root.

```bash
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$PWD/data/mpl" MPLBACKEND=Agg
python -m src.unified.bagging
python -m src.unified.bagging_report
python -m src.unified.bagging_checks
bash scripts/build_parallel_score.sh
python -m src.unified.bagging_controls
python -m src.unified.bagging_references
python -m src.unified.bagging_summary
python -m pytest -q tests/test_bagging.py tests/test_daily.py tests/test_primary.py tests/test_diagnostics.py
```
