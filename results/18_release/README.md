# FLMAIDS | Matched evaluation and application

[Paper PDF](paper.pdf) · [Tables](tables.tex) · [Replacement paragraphs](manuscript.tex) · [PDF crosswalk](../../docs/application/CORRECTIONS.md) · [Run the application](../../docs/application/README.md) · [Downloadable dashboard](dashboard.html) · [Full research catalog](../DEMO.md)

**Use FedXgbBagging for parallel operation.** Cyclic had higher mean F1 and recall in both main comparisons. Bagging trained faster and exchanged fewer bytes in every pair. On the independent clients it also had higher precision and lower FPR. If missed incidents dominate cost and serial updates are acceptable, evaluate Cyclic first. The 900-tree CERT detector and the 240-tree demonstration are distinct models.

## Test results

Percentages are seed means. Areas are fractions. Each row uses its own validation cutoff. [Means, sample SDs and sample sizes](summary.csv) · [Paired differences](paired.csv) · [Historical ten-method CERT screening](../../docs/daily/analysis/all-methods.csv) · [90-tree efficiency reference](../04_model_optimization/README.md)

| Study | Method | Accuracy | Balanced | Precision | Recall | F1 | FPR | PR-AUC | ROC-AUC |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [CERT](cert.csv) | Bagging | 99.942 | 98.72 | 86.01 | 97.50 | 91.07 | 0.051 | .9880 | .999958 |
| CERT | Cyclic | 99.944 | 98.75 | 86.14 | 97.54 | 91.29 | 0.049 | .9871 | .999950 |
| [Clients](controls.csv) | Pooled XGBoost | 99.596 | 81.48 | 75.51 | 63.12 | 68.54 | 0.148 | .7241 | .9802 |
| Clients | Pooled MLP | 99.470 | 80.20 | 63.01 | 60.65 | 61.56 | 0.257 | .6591 | .9834 |
| Clients | FedAvg | 99.422 | 76.17 | 60.83 | 52.60 | 55.80 | 0.249 | .5983 | .9758 |
| Clients | FedProx | 99.434 | 76.57 | 61.33 | 53.38 | 56.78 | 0.242 | .6102 | .9787 |
| [Clients](detection.csv) | Bagging | 99.525 | 77.90 | 70.28 | 55.97 | 62.16 | 0.170 | .6604 | .979073 |
| Clients | Cyclic | 99.517 | 78.54 | 68.58 | 57.27 | 62.30 | 0.187 | .6533 | .978843 |
| [Fresh population](replication.csv) | Bagging | 99.54 | 78.47 | 75.49 | 57.07 | 64.89 | 0.142 | .7043 | .9842 |
| Fresh population | Cyclic | 99.55 | 79.68 | 74.45 | 59.51 | 66.09 | 0.154 | .7082 | .9844 |

![Matched detection, wall time and payload](comparison.png)

| Study | Rounds or visits | Fit seconds | Payload MB | Infer ms per batch | Model kB | Process RSS MB |
|---|---:|---:|---:|---:|---:|---:|
| CERT Bagging | 180 | 13.27 ± 1.14 | 130.53 ± 10.34 | 480.92 | 1267.17 | 2255.87 |
| CERT Cyclic | 900 | 32.32 ± 2.63 | 207.50 ± 11.51 | 469.28 | 1274.01 | 2195.02 |
| Independent Bagging | 48 | 1.92 ± .16 | 23.21 ± .11 | 43.85 | 384.84 | 1397.75 |
| Independent Cyclic | 240 | 4.16 ± .18 | 47.19 ± .23 | 39.96 | 384.60 | 1441.75 |

**Uncertainty.** Bagging minus Cyclic F1 in percentage points was −0.21 [−1.99, +1.56] on CERT, −0.14 [−1.72, +1.45] on the original clients and −1.20 [−2.17, −0.22] on the fresh draw. Cyclic won 6/10, 4/5 and 5/5 F1 pairs respectively. Intervals use the mean paired difference ± Student t critical value times its standard error, two-sided 95%, without multiplicity adjustment. Seeds repeat the same examples. Intervals quantify run variation, without proving equivalence or transfer to other employers. [F1 histograms](histograms.pdf) · [Cost table](models.tex)

**Measurement.** Offline fit excludes TLS, final deployment, feature extraction and threshold search. CERT includes matrix creation, client trees start from prepared matrices. Payload sums serialized training uploads and broadcasts. CERT uses JSON for Bagging and UBJ for Cyclic, which confounds the traffic comparison. Client trees and final tree sizes use UBJ. Inference includes deserialization and batch prediction, plus averaging on clients. CERT sums component times before averaging and EWMA. Peak RSS sampled every 10 ms includes runtime, shared data and retained memory. It can miss short spikes and cannot measure per-client memory. Decimal MB and kB. Shared Apple Silicon host, overlapping jobs and different batching prevent portable speed claims.

## Data, operating points and errors

**CERT.** The [matched replay](../../src/application/cert_comparison.py) verified all non-timing fields against [the previous run](../17_review/cert.csv). The frozen six-component recipe uses five department clients, 900 trees, 180 training exposures per row and effective rate .08. Seeds 17, 29, 43, 59, 71, 83, 97, 107, 127 and 149 vary assignments. Active account-days use same-account event labels. Train before November 2010 (209,182), validate November–December (37,241), test 2011 (84,029 including 244 positive). The mean score is mapped at its validation F1 cutoff to .70, then the larger of current and causal EWMA (.75) is thresholded at validation F2. State restarts per evaluation window. [99.10%](../../docs/blend/BALANCED.md) remains retrospective. The recipe originated with Bagging. Matching it does not establish the best possible Cyclic configuration.

**Independent clients.** [Data, schema and generator](../../synthetic/departments/README.md) remain unchanged. The January–August, September–October and November–December windows have 88,738, 22,884 and 22,094 active days (608, 179 and 154 positives). Employees may recur. Only counts and causal histories enter models. One-to-four-day latent incidents precede activity sampling. Legitimate bulk work on 2.8% of benign days overlaps malicious activity. Daily totals omit intent, detailed destinations and event order. Paired logon and device counts are redundant. Roles differ in weekend work, activity mix and incident prevalence. The generator cannot establish a theoretical accuracy ceiling.

**Selection.** [Tree search](validation.csv) · [Lock](lock.json) · [Control search](control_validation.csv) · [Control lock](control_lock.csv). Before reading test features for selection, each method evaluated five components per feature family on seeds 211 and 223, then all ten equal-weight pairs per family. At the lowest validation F1-maximizing threshold, rank by mean of balanced accuracy and F1, then PR-AUC and deterministic IDs. Recalibrate on validation for seeds 17, 29, 43, 59 and 71. Detection uses raw scores. Each tree component has 120 trees, 90% row and column sampling, regularization 1. The shared tree grid varies depth, class weight, rate and local steps. The [neural controls](../../src/application/release_controls.py) use training-only scaling, square-root inverse class ratio, ten epochs or rounds per component, SGD rates .01–.1 and FedProx coefficient .1. Equal search counts do not equalize computational work. Central controls pool synthetic training rows offline. The federated application never uses pooled models.

**Feature audit.** The [89-input history set](../../src/application/core.py) includes 48 log-count, deviation and prior-week values, 28 workload-adjusted features and 13 measures of variability. The 111-input profile adds eight within-user relative activity contrasts plus 14 joint and lagged summaries. For counts A and B, estimate r = (1 + prior sum A)/(1 + prior sum B), then standardize A − rB by √(1 + rB(1 + r)). Contrasts start after seven observed days. Joint loads combine mail, copying or session activity with after-hours anomalies over up to three active days. Best validation objectives rose from .7083 to .7324 for Bagging and .7048 to .7216 for Cyclic. Both selected depths 3 and 5, weights 2 and 10, effective rate .08 and one local tree per visit.

Compared with [the previous study](../17_review/README.md), Bagging gained 8.08 points of precision and 1.18 F1 but lost 4.16 recall and 2.03 balanced accuracy. Cyclic gained 2.76 F1 with half its earlier trees. Budgets and search changed alongside features. Neither F1 improvement has a paired 95% interval excluding zero. Finance recall was 38.82% for Bagging and 45.88% for Cyclic on just 17 positives. Mail incidents were hardest (39.53% and 44.65% recall). The prior test window was already studied. A fresh draw with unchanged generator seed parameter set to 20260703 supplied 22,065 test days and 164 positives. Histories start independently even where synthetic identifier strings recur. Models and cutoffs were reused unchanged. This is one new simulated sample.

![Curves, validation prefixes and scenario outcomes](curves.png)

[Curve points](curves.csv) · [Prefix scores](prefix.csv) · [Scenarios](scenarios.csv) · [Site counts](departments.csv) · [Site plot](departments.pdf). Curves show five runs, legends give mean full-domain trapezoidal areas. ROC is cropped at .25 FPR. Validation points use equal prefixes from both locked components at ten-tree intervals. They describe reconstructed ensembles, without claiming an online checkpoint. Shading and error bars show sample SD.

## Secure application

[Seven modes](security.csv) · [Access replay](recovery.csv) · [Security tables](security.tex) · [Security chart](security.pdf) · [Recovery chart](recovery.pdf)

| Mode | Full / resumed | Full / resumed ms | FL seconds | Wire / extra MB | Local µs |
|---|---:|---:|---:|---:|---:|
| Hybrid fresh | 250 / 0 | 3.616 / — | 2.127 | 33.162 / 7.972 | 5.63 |
| Hybrid PSK | 5 / 245 | 3.024 / .877 | 1.917 | 28.965 / 3.775 | 5.53 |
| Hybrid PSK + adaptive keys | 5 / 245 | 3.177 / .864 | 1.896 | 28.965 / 3.775 | 9.88 |
| Persistent | 5 / 0 | 3.376 / — | 1.840 | 25.418 / .228 | 5.50 |
| Planned reconnect | 5 / 20 | 3.578 / .886 | 1.827 | 25.734 / .545 | 5.44 |

Three seeds (17, 29, 43), seven shuffled modes including classical PSK and lattice full. Five workers exchanged 240 updates and ten final deliveries. All 21 runs matched model and prediction digests and the validation cutoff. Payload transcripts and decision digests matched within seed. Full and PSK reconnect at every exchange. Persistent minimizes measured wire overhead. The application uses verified resumption after every twelve exchanges. Hybrid TLS 1.3 uses X25519 + ML-KEM-768, ML-DSA-65 certificate authentication on full connections, AES-256-GCM and zero early data. Ticket lifetime is 300 seconds. Risk never weakens transport. Wire counts cover TLS and framing, excluding TCP/IP. Local cost includes policy processing and a 4 KiB resource round trip when authorized. No remote reviewer delay was measured.

**Recovery.** A false direct denial can persist because lower subsequent risk alone cannot restore a revoked session. On average 33.3 benign days triggered direct denial. Another 1,583.7 were blocked by prior holds without approval. Simulated successful review after one eligible low reduced the latter to 105.7, with malicious days released rising from 42.7 to 46.0. Requiring two low observations at least a day apart, starting at least a day after revocation and resetting on higher risk, gave 175.0 and 45.7. Signed, scoped identity/MFA and independent administrative approval remain mandatory for restoration. The simulation assumes every eligible review succeeds. Activity labels cannot verify entitlement. Default to withholding access when proof is missing. Deployment needs persistent state, real reviewers, external identity services, protected endpoints and testing across networks. Trusted client threads share a process. Model updates and aggregate evaluation can still disclose information.

[PDF source](paper.tex) · [Vector comparison](comparison.pdf) · [Vector diagnostic panels](curves.pdf) · [Regeneration script](../../scripts/reproduce_release.sh). All six figure sets include vector PDF and 300 dpi PNG.

## Verification record

A separate execution of the reproduction script repeated both searches, all client fits and all application modes. All 240 candidate rows, model and prediction digests, site counts, 4,096 curve points, 240 prefix measurements, scenario counts and review decisions matched. Clocks and RSS varied. Total transmitted bytes differed by at most six bytes per run. The independent CERT replay was checked against the earlier aggregate CSV before the script copied the verified release CSV. The root test suite passed 138 tests. Contributor suites passed another nine tests in isolated copies. The supplied PDF served as the paper source. No live Overleaf changes are included.
