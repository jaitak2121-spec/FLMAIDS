# Can bagging raise balanced accuracy without sacrificing alert quality?

## Design

This is a follow-up on the existing chronological window. The original test metrics were already known. No independent cohort is available. The comparison is descriptive, and the same people may appear across windows. A seed changes department assignments, not the test population.

The reference is [PR1 scoring at the validation F1 cutoff](balance.csv), with α=.25 and the original 120-tree FedXgbBagging. Target mean balanced accuracy ≥97%, precision ≥83.99% and F1 ≥86.74%. The stronger [revised gate](integrated.csv) is an additional comparison.

Training used days before November 2010, validation used November and December 2010 and testing used 2011. We kept the five department clients and ten seeds. Each round fits one tree per client concurrently on its assigned data and appends all five in order. Training used the existing local simulator. This experiment measures detection and simulated access decisions. It does not repeat transport timing.

| Candidate | Features | Depth | Positive weight | Trees |
|---|---|---:|---:|---:|
| Frozen reference | Original 48 | 5 | 5 | 120 |
| history | Activity history | 5 | 5 | 120 |
| deep | Activity history | 7 | 10 | 180 |
| light | Activity history | 4 | 2 | 180 |
| metadata | Daily metadata | 5 | 5 | 120 |
| regular | Daily metadata | 4 | 2 | 180 |
| blend | Equal mean of all six probabilities within each seed | Mixed | Mixed | 900 |

Activity history adds 144 features. For six event counts and their presence indicators we compare the preceding 3, 14 and 45 active days to earlier days of the same account. Inputs include recent and earlier means, their difference and today's deviation from the earlier mean. Daily metadata adds 44 columns using ten same-day PR fields plus USB connections and three historical comparisons. No full-period primary PC, labels, insider lists, domain leak indicator or keylogger keywords enter the model. The [code](../../src/security/target.py) lists the fields. Feature normalization uses training statistics only.

Each candidate also runs with a persistence adjustment multiplying today's odds by one plus eight times the preceding per-user exponentially weighted score (α=.4, zero initialization). Each window starts with empty score history. For each variant, calibrate at the validation F1 cutoff, apply the AEE causal risk function with α in {.25, .5, .75}, then select a validation Fβ cutoff with β in {1, 1.5, 2}. A common configuration is selected across seeds. Cutoffs are seed-specific. Among 126 settings, require validation mean precision ≥90% and F1 ≥87%, then maximize mean balanced accuracy, breaking ties by mean F1. [Validation records](target_validation.csv) freeze the choice before test scoring.

## Locked result

Commit a4e5f2a locked the blend with α=.75 and F2 threshold selection, without the additional persistence adjustment. Validation averaged 98.10% balanced accuracy, 90.89% precision and 93.40% F1. Only this selected configuration was evaluated on the test window. The four-tier simulator ran on each scored day with synthetic 4 KiB requests, simulated approval and daily reinstatement. We verified that every denial matched the threshold decision. Step-up averaged 1,589.2 requests per seed. The resulting workload needs separate review.

| Test metric | Original PR1 scoring on our bagging model | Blend mean ± sample SD |
|---|---:|---:|
| Balanced accuracy | 95.38% | 98.72 ± 1.07% |
| Precision | 83.99% | 86.01 ± 9.29% |
| Recall | 90.82% | 97.50 ± 2.16% |
| F1 | 86.74% | 91.07 ± 5.07% |
| Accuracy | 99.9178% | 99.9423 ± 0.0388% |
| Average precision | 95.78% | 98.81 ± 0.57% |
| False positives | 46.7 | 42.4 ± 35.2 |
| Missed malicious days | 22.4 | 6.1 ± 5.3 |

[Seed outcomes](target_test.csv) cover 84,029 test days, 244 malicious. The means meet all targets. Only five seeds (29, 43, 59, 71 and 83) meet them simultaneously. Seed 127 yielded 128 false positives and 65.41% precision. Seed 107 missed 18 positives and reached 96.31% balanced accuracy. Mean seed metrics are not metrics of the mean confusion counts.

Paired mean changes in percentage points with approximate 95% t intervals over ten seed differences (mean ± 2.262 × sample SD / √10) were +3.34 [0.91, 5.77] balanced accuracy, +4.33 [1.73, 6.93] F1 and +2.03 [−5.49, 9.54] precision. Precision preservation remains uncertain. Eight seeds improved balanced accuracy, eight improved F1 and five improved precision. These intervals describe sensitivity to partitioning within this data only. Confirm on untouched dates or another cohort before deployment.

The blend trains six separate federated ensembles per partition. Its 900 trees cost 7.5 times the baseline tree count. No claim is made about proportional wall time, network volume or encryption improving detection. Preserve the single model as a lower-budget comparator.

## Reproduction

Use the [runbook](REPRODUCE.md) in a fresh disposable checkout with frozen models and the PR1 reconstruction from src.security.unseen. Move the two published target CSVs aside in that checkout before running. The commands intentionally refuse to overwrite the public CSVs.

~~~bash
python -m pytest -q tests/security/test_target.py
python -m src.security.target fit
python -m src.security.target extra
python -m src.security.target select
python -m src.security.target evaluate
~~~
