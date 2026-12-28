# FLMAIDS research results
## Separate experiment · five synthetic FL clients

[Department datasets and generation protocol](../synthetic/departments/README.md) · [Bagging vs Cyclic](14_synthetic_clients/README.md) · [Figure](14_synthetic_clients/comparison.png) · [Ten paired runs](14_synthetic_clients/runs.csv)

HR, Finance, IT, Operations and Sales have independent synthetic employee populations. This experiment uses 120 trees per method. Its results are separate from the primary CERT detector and the L1/L2 workflow studies.

[Complete demonstration catalog](DEMO.md) · [L2 latency histograms](13_two_layer/latency_histograms.pdf) · [Full L1 and L2 datasets, examples and methodology](../synthetic/README.md)

## Two-layer security evaluation

[Eight paper tables and architecture](13_two_layer/README.md) · [Means and standard deviations](13_two_layer/summary.csv) · [Supplementary datasets and reproduction](../synthetic/README.md) · [Figure](13_two_layer/workflows.pdf)

**CERT detection.** The 900-tree detector retained 98.72% balanced accuracy and 91.07% F1 across ten runs. The 90-tree alternative scored 94.61% and 86.91%. The separate 99.10% threshold analysis remains retrospective.

**Employee access (L1).** On 84,029 simulated requests, strict thresholds blocked 1.3 more misuse attempts per run than lenient thresholds, at the cost of 17.4 additional false denials. Misuse was drawn independently of employee behavior. Most misuse with valid permissions passed. MFA and administrator actions were simulated.

**Department communication (L2).** Across 45,000 verified loopback exchanges, persistent hybrid mutual TLS used the least traffic. On the same reconnect schedule, verified PSK saved 14.14 MB per 900 exchanges compared with fresh handshakes. Both security approaches kept employee risk out of TLS negotiation.

[Matched security comparison](./13_two_layer/README.md#matched-security-comparison) · [Paired differences](./13_two_layer/paired.csv)

| Synthetic workload | Static keys | Adaptive keys | Matched outcome |
|---|---:|---:|---|
| L1 lenient | 5.21 µs | 5.15 µs | 273.9 misuse attempts blocked, 202.4 false denials |
| L1 strict | 5.08 µs | 5.26 µs | 275.2 misuse attempts blocked, 219.8 false denials |
| L2 persistent | 1.130 ms | 1.108 ms | 2.17 MB overhead per 900 exchanges |
| L2 reconnect with PSK | 2.441 ms | 2.686 ms | 14.57 MB overhead per 900 exchanges |

L1 times measure mean request enforcement. L2 times measure mean exchange latency with identical TLS settings. Employee key handling runs outside the transport timer. L2 differences reflect run variability.

**Earlier comparison tables**

1. [All ten methods in the original IID and department benchmarks](12_paper_ready_results/FINAL_RESULTS.md#1-all-ten-methods)
2. [Matched FedXgbBagging versus FedXgbCyclic](12_paper_ready_results/FINAL_RESULTS.md#2-fedxgbbagging-versus-fedxgbcyclic)
3. [Both security approaches on the 900-tree blend](12_paper_ready_results/FINAL_RESULTS.md#3-static-hybrid-pq-tls-versus-risk-adaptive-hybrid-pqac)

**[Print the primary 900-tree results](../docs/blend/FLMAIDS_primary_results.pdf)**

## Primary detector · 900-tree blend

**98.72% balanced accuracy, 86.01% precision, 97.50% recall and 91.07% F1.** Across both security approaches, all 40 training runs on the original ten seeds preserved the locked predictions. Persistent A/B training averaged 13.69/13.44 s with 139.83 MB. Both paired timing intervals include zero. Use persistent hybrid TLS, verified PSK on reconnect and a separate adaptive employee access gate.

**The primary model exceeded 97% balanced accuracy in 9 of 10 runs** (mean 98.72%, sample SD 1.07 percentage points). The separate 99.10% result uses a different threshold rule on the same previously examined days. [Balanced comparison and limitations](../docs/blend/BALANCED.md) · [Per-run counts and scores](../docs/blend/balanced_audit.csv)

[Matched results and graph](../docs/blend/README.md) · [LaTeX](../docs/blend/table.tex) · [Statistics](../docs/blend/summary.csv)

**[Print the earlier 90-tree comparison](12_paper_ready_results/print/FLMAIDS_results.pdf)** · [Preview pages and download tables](12_paper_ready_results/print/README.md)

[Paper brief](12_paper_ready_results/FINAL_RESULTS.md) · [Tables and figures](12_paper_ready_results/README.md) · [Measured differences and 95% intervals](../docs/paper/summary.csv) · [Reproduce](../docs/paper/METHODS.md) · [Historical studies](historical/README.md) · [Complete CSV index](historical/INDEX.md)

**The 90-tree reference is useful for frequent model updates.** The optimized fit averaged 0.720 seconds, about half the 120-tree reference time. It gave up 0.20 percentage points of balanced accuracy. The 120-tree reference led the current federated controls on mean balanced accuracy.

This directory brings the complete experimental evidence together. Each topic links directly to its original measurements. Most CSVs and figures live in `docs/` so earlier citations stay valid. The primary study includes ten department assignments on one test population. Results in the historical section use their original splits, operating points, seed counts and hardware.

## A. What MAIDS motivated

MAIDS asks whether an agent should receive access to cloud data. FLMAIDS asks how departments can learn from their own records, exchange updates securely and make day-end employee decisions. The original publication reported 95.55% accuracy and 95.20% F1 on its extended agent scenario. The tasks and class mixes differ. [08 · Published reference and pooled comparison](08_maids_vs_flmaids/README.md)

## B. Who and what we scored

Each row represents an active CERT r4.2 account-day. Training ends in October 2010. We calibrated in November–December, then evaluated all 84,029 days in 2011, including 244 malicious days. We averaged sensitivity and specificity to obtain balanced accuracy. Always predicting benign achieves 99.710% ordinary accuracy, 50% balanced accuracy and zero recall. Day-end scores use histories available by that date. The test period had been studied previously. [01 · Labels, splits and leakage checks](01_dataset_and_methodology/README.md)

## C. Earlier centralized and federated controls

The pooled reference led detection. The federated alternatives let each client keep training records locally. Values are ten-seed means on the full chronological window. Precision, recall and F1 use the same frozen cutoff per model and seed.

| Method | Accuracy | Balanced accuracy ± SD | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Pooled XGBoost 120 | 99.980% | 98.15 ± 0.00% | 96.71% | 96.31% | 96.51% | .9953 | .99998 | .0095% |
| Cyclic 120 | 99.776% | 91.96 ± 9.41% | 69.06% | 84.10% | 75.12% | .8410 | .96597 | .1784% |
| Bagging 120 | 99.918% | **94.81 ± 2.63%** | 84.93% | 89.67% | 86.75% | .9470 | .99970 | .0520% |
| Bagging 90 | 99.921% | 94.61 ± 2.14% | 85.24% | 89.26% | **86.91%** | .9479 | .99972 | .0485% |

![Balanced accuracy by model](../docs/paper/balanced.png)

[02 · Baselines, confusion matrices, PR and ROC](02_centralized_and_federated_models/README.md) · [Model CSV](12_paper_ready_results/models.csv) · [Individual seed metrics](../docs/paper/models.csv)

[Unique accounts detected](02_centralized_and_federated_models/accounts.csv) · [Scenario table](12_paper_ready_results/print/scenario_recall.csv)

![Detection curves and scenario recall](12_paper_ready_results/print/scenarios.png)

## D. How the two federated methods train

Cyclic sends the updated model to one department at a time. Bagging sends one common model to all five clients and merges five new trees per round. Both 120-tree controls process 24 passes over the combined training rows. Computation and exchange use different update orders and encodings. Units below are decimal. Inference covers the entire test batch.

| Model | Rounds or steps | Fit s ± SD | Prediction ms | Peak RSS MB | Storage kB | Simulated exchange MB |
|---|---:|---:|---:|---:|---:|---:|
| Central 120 | Local | 1.707 ± .035 | 56.04 | 1,005 | 165.2 | 0 |
| Cyclic 120 | 120 | 2.535 ± .149 | 51.96 | 1,015 | 152.7 | 20.42 |
| Bagging 120 | 24 | 1.508 ± .105 | 60.11 | 1,023 | 194.7 | 16.30 |
| Bagging 90 | 18 | .720 ± .068 | 45.70 | 1,029 | 145.6 | 9.02 |

## E. Why we chose parallel Bagging

At equal tree count, Bagging trained faster in ten of ten pairs. Its balanced accuracy led in eight. Cyclic had a smaller checkpoint, faster prediction and an unstable run on seed 239. A validation-only rate diagnostic improved Cyclic F1. The evidence supports parallel training for frequent updates. [03 · Matched comparison and sensitivity](03_cyclic_vs_bagging/README.md)

![Training time and test balanced accuracy](02_centralized_and_federated_models/time_quality.png)

## F. What optimization bought

Validation selected 90 trees with 48 features. Relative to Bagging 120, fitting fell 52.2%, model storage fell 25.2% and payload fell 44.7%. Peak process memory **rose by 5.1 MB**. F1 changed by +0.16 points and balanced accuracy by −0.20 points. Both paired 95% intervals include zero. The historical 900-tree blend reached 98.72% balanced accuracy and 91.07% F1 on ten previous seeds at a different F2 operating point. The supporting historical transport sample contains just three seeds.

[04 · Search, tree counts and archived blend](04_model_optimization/README.md) · [Validation frontier](../docs/paper/frontier.csv) · [10 · Statistical interpretation](10_statistical_analysis/README.md)

## G. Earlier 90-tree security controls

Eighty loopback runs used the selected detector. A keeps a static hybrid link profile. B shares that profile and adds employee-tier key derivation. Each cell below averages ten complete fits. TLS call time, component latency and handshake time have separate measurement scopes.

| Condition | FL wall time ± SD | Traffic | Full handshake | Verified resumption |
|---|---:|---:|---:|---:|
| A1 · fresh each round | .764 ± .083 s | 12.872 MB | 2.68 ms | — |
| A2 · persistent | .700 ± .086 s | 10.185 MB | 3.95 ms | — |
| B1 · persistent | .696 ± .083 s | 10.185 MB | 3.73 ms | — |
| A3 · PSK reconnect | .724 ± .090 s | 11.435 MB | 3.78 ms | .575 ms |
| B2 · PSK reconnect | .719 ± .070 s | 11.435 MB | 3.93 ms | .573 ms |

![Matched hybrid transport runs and laboratory controls](../docs/paper/security.png)

The paired A/B time intervals include zero under both schedules. PSK reduced handshake latency by about 85% in A3. Complete training averaged 5.2% less time than fresh handshakes every round. Persistent A2 had the lowest hybrid communication cost alongside B1. [05 · Cryptographic components](05_cryptographic_benchmarks/README.md) · [06 · Eight transport arms](06_security_comparison/README.md)

## H. Selected architecture

Keep hybrid TLS 1.3 sessions open between trusted departments and the trusted aggregator. Authenticate peers with ML-DSA-65, negotiate X25519 + ML-KEM-768 and encrypt records with AES-256-GCM. Verify PSK resumption on reconnect. Employee risk affects local access only. [09 · Architecture and assumptions](09_final_architecture/README.md)

![Trusted departmental links and local employee risk](../docs/paper/architecture.png)

## I. Earlier employee access replay

The gate scores completed days. The service simulates one 4 KiB request per day. E5 uses fixed session keys and E6 derives keys for monitoring and step-up. Across 840,290 paired simulated requests the actions were identical.

| Policy | Mean access | Malicious days denied / 244 | False denials | Benign challenges |
|---|---:|---:|---:|---:|
| Allow-all replay | 4.411 µs | 0 | 0 | 0 |
| E5 · fixed keys | 4.856 µs | 217.8 | 40.6 | 47.6 |
| E6 · adaptive keys | 4.894 µs | 217.8 | 40.6 | 47.6 |

![Employee replay](../docs/paper/access.png)

[07 · Four tiers and EWMA](07_ewma_and_access_control/README.md) · [Access CSV](../docs/paper/access.csv)

## J. Findings and limitations

The primary blend met the targets of 97% balanced accuracy and 90% F1. The 90-tree reference missed both. Precision and missed malicious days remain important operating costs. The program uses a trusted simulator, shared Mac, loopback network, previously examined test cohort and simulated authentication. Client updates are visible to the server. Prospective validation on new data and real network and identity infrastructure would improve external validity.

[11 · Security and regression checks](11_security_validation/README.md) · [12 · Paper and meeting material](12_paper_ready_results/README.md) · [All archived experiments](historical/README.md) · [Every source CSV](historical/INDEX.md)
