# Legitimate bulk work and first-day detection

[Paper supplement](supplement.pdf) · [LaTeX ZIP](Overleaf.zip) · [Design](PROTOCOL.md) · [Graphs](report.pdf) · [LaTeX table](comparison.tex) · [All means](means.csv) · [Per-client results](site_means.csv) · [New feature files](../../synthetic/behavior_v2/README.md)

**Keep the original FedXgbBagging demo.** Its checkpoint and prediction digests, validation cutoff and confusion counts matched the archive in all five seeds. The original won the [validation selection](selection.csv). The main alternatives improved different test measures at a cost. No deployed detector, security setting, CERT result or simulation label changed.

## Original demo and diagnosis

Seed 17 scored 22,094 days. It correctly cleared 21,905, alerted on 35 benign days, missed 67 and detected 87. Accuracy was 99.54%, balanced accuracy 78.17%, precision 71.31%, recall 56.49% and F1 63.04%. These are one replay's metrics. The table below averages five seeds.

* **Bulk work.** The [generator](../../src/departments/generate.py) uses the same copy, mail and administration processes for legitimate bursts and malicious activity, with overlapping strengths. Of 602 legitimate bulk days, 34 triggered alerts (13 file, 9 mail, 12 administrative). Only one of the remaining 21,338 benign days triggered an alert. The median alerted bulk file day involved 130 file actions and five USB mounts. The median detected first file incident involved 120.5 and 5.5. This overlap explains why a volume rule alone cannot resolve intent. Suppressing bulk activity using the hidden simulation flag would leak truth.
* **First days.** Detection reached 17/61 first positives versus 70/93 continued positives. The 44 misses comprised 14/20 file, 17/21 mail and 13/20 administration starts. Missed first mail days had median 48 emails and 20 attachments versus 83 and 43 when detected. Of the 44 misses, 25 were below the simulator's incident-strength median, compared with 3 of 17 detected starts. Early days lack the corroboration available in repeated activity. First means first after a nonpositive active day or no previous observation. Adjacent incidents can merge by this definition. These counts describe days, not unique people or time to detection.
* **Imbalance and heterogeneity.** Training contained 608 positives in 88,738 days, validation 179 in 22,884 and test 154 in 22,094. Always predicting benign gives 99.30% accuracy. Local training prevalence varied from 0.49% in Operations to 1.07% in IT. Mean email volume ranged from 11.57 in Operations to 48.12 in Sales. Equal tree counts give small sites as many contributions as large ones. Scaling learning rates by normalized square-root site size improved mean recall but increased alerts. Removing class weights reduced false alarms and recall. Neither contrast identifies a single cause.
* **Integrity.** All five local files regenerated exactly with unique employee-days, disjoint accounts across sites, complete counts and labels agreeing with the incident state. Removing both outcome fields and truncating future rows at four boundaries preserved earlier inputs. The simulator itself defines the ground truth. It does not validate real workplace intent. [Audit](audit.csv) · [Feature counts](views.csv) · [Error groups and medians](diagnosis.csv) · [Paired alert changes](transitions.csv)

## Matched comparisons

Mean percentages at validation F1 cutoffs. Counts are means per run. First is recall on the same 61 first positives.

| Training or inputs | Balanced | Precision | Recall | F1 | First | Bulk FP | All FP |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 77.90 | 70.28 | 55.97 | 62.16 | 28.20 | 34.6 | 37.2 |
| Unweighted | 77.20 | 72.81 | 54.55 | 62.22 | 27.21 | 29.4 | 31.8 |
| Local ratio | 78.16 | 70.06 | 56.49 | 62.48 | 27.21 | 34.6 | 37.4 |
| Site scaling | 79.13 | 69.35 | 58.44 | 63.29 | 30.49 | 36.8 | 40.2 |
| 900 trees | 77.91 | 74.93 | 55.97 | 63.12 | 24.59 | 28.6 | 32.2 |
| 900 slow | 78.67 | 68.43 | 57.53 | 62.33 | 32.13 | 39.4 | 41.6 |
| Peer | 78.66 | 67.15 | 57.53 | 61.65 | 33.44 | 41.6 | 45.0 |
| Combined | 78.68 | 70.05 | 57.53 | 62.99 | 26.56 | 34.8 | 38.8 |
| Compact | 78.32 | 63.09 | 56.88 | 59.56 | 26.89 | 41.0 | 52.4 |
| Compact shallow | 75.50 | 67.81 | 51.17 | 58.10 | 20.66 | 29.6 | 38.0 |
| Compact weighted | 77.48 | 61.81 | 55.19 | 58.15 | 24.59 | 39.6 | 53.0 |
| Compact scaled | 76.66 | 66.14 | 53.51 | 59.07 | 22.30 | 34.8 | 42.6 |

The 900-tree run used 311.70 MB versus 23.21 MB of serialized training traffic. Its apparent F1 gain of 0.96 percentage points had a paired 95% interval from −1.26 to +3.18. It caught 15.0 first days versus 17.2. The peer features caught 20.4, with 45.0 false alarms versus 37.2. Applying the additional validation alarm limit to 900 trees raised precision to 79.33% while first-day recall fell to 19.34%. Neither test observation determined the chosen model. On three new populations, Combined averaged 65.29% F1 versus 65.10% for the original. The paired difference interval spans −1.42 to +1.79 points. These fits share a simulator and training data. Evidence for generalization to real organizations is limited.

[All scores and confusion counts](scores.csv) · [Client counts and rates](clients.csv) · [Transfer means](transfer.csv) · [Uncertainty](paired.csv) · [Validation and timings](validation.csv) · [Frozen choices](lock.json)

![Performance](comparison.png)
![Error matrices](confusion.png)
![Client results](departments.png)

## Reproduction

Use the repository environment. From the root choose new directories to leave the archive unchanged. The study uses real local fits and serialized model lengths in a single-process simulation. It excludes TLS. Some training processes overlapped, so timing is descriptive and unsuitable for a hardware speed ranking. F1 and Limit reuse each fitted checkpoint. The dose of class weighting in Local ratio is the square root of the local negative-to-positive ratio. Combined and Compact transfer checks were specified before scoring. The historical test motivated these hypotheses and is not a new holdout.

~~~bash
export OMP_NUM_THREADS=1
export BULK_OUTPUT=$(mktemp -d)
export BULK_VIEW="$BULK_OUTPUT/views"
python -m src.bulk.audit
python -m src.bulk.fit profile peer combined compact
python -m src.bulk.select
python -m src.bulk.evaluate
python -m src.bulk.report
~~~
