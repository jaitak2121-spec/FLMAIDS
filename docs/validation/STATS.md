# Statistical validation

[Seed runs](primary/runs.csv) · [Additional five seeds](repeat/runs.csv) · [Summary](summary.csv) · [Paired effects](effects.csv) · [Account bootstrap](accounts.csv) · [Checkpoint checks](replay.csv)

Each seed contributes one value per method and condition. The primary seeds are 17, 29, 43, 59 and 71. Tree stability adds 83, 97, 107, 127 and 149. Seed variation includes assignment, cyclic ordering and neural initialization, which cannot be separately identified here. Deterministic pooled scores have zero observed variation across seeds. This does not imply zero sampling uncertainty.

Summary intervals use mean ± t(.975, n−1) times sample SD divided by √n. They describe seed variation conditional on this corpus. Boundary spillover is possible. Paired effects are federated minus same-seed pooled results, with speedup defined as pooled seconds divided by federated seconds. The cpu5 arm is a separate matched-thread sensitivity. Repeated timings share a host and may be correlated. No multiple-comparison significance claim is made.

| Ten seeds, department | Accuracy % ± SD | Mean F1 ± SD | F1 seed interval | Seconds ± SD |
|---|---:|---:|---:|---:|
| Bagging | 99.917 ± .040 | .867 ± .050 | .831–.903 | 1.450 ± .113 |
| Cyclic | 99.914 ± .039 | .862 ± .054 | .823–.901 | 2.424 ± .159 |
| Pooled | 99.980 ± .000 | .965 ± .000 | .965–.965 | 1.702 ± .071 |

Bagging beat cyclic on accuracy in six of ten pairs, F1 in seven and elapsed time in ten. Mean recall was .908 and .909 respectively. Rankings vary by seed. The main five-seed comparison gives a larger F1 difference than the ten-seed check.

For test uncertainty, sample 889 account clusters with replacement 2,000 times with RNG seed 2026. Preserve all days for each chosen account and share multiplicities across methods and primary seeds. Recompute each seed's confusion measures, then average within replicate. The central 95% of paired bagging minus cyclic differences spans −.0103 to +.0631 percentage points of accuracy and −.032 to +.086 F1. Against pooled trees the F1 interval is −.148 to −.032. Intervals condition on fitted models. They do not include retraining, temporal drift, cross-account campaign dependence or selection bias. A new test window remains essential.
