# FLMAIDS research results

[Five independent synthetic companies](../synthetic/companies_v1/README.md) · [Study 24 results and graph](../results/24_companies/README.md)

**[Study 23 · Bagging validation and alert costs](23_bagging/README.md)** · [Graphs](23_bagging/operating_points.png) · [All scores](23_bagging/summary.csv)

The primary CERT result remains 98.72% balanced accuracy and 91.07% F1. Optimizing balanced accuracy alone reached 99.78% on CERT and 93.78% on synthetic clients, with substantially more false alarms. The application defaults are unchanged.

[Study 22 · Third paper, CERT replay and independent client comparison](22_edition/README.md)

[First-day detection, 900-tree comparison and five client feature files](21_bulk/README.md)

## Matched comparison · Study 20

[Results and figures](../results/20_investigation/README.md) · [Paper PDF](../results/20_investigation/paper.pdf) · [Overleaf ZIP](../results/20_investigation/Overleaf.zip) · [MAIDS comparison](../results/20_investigation/maids.csv) · [Five departments](../synthetic/departments/README.md) · [Three independent replications](../synthetic/replications/README.md)

**FedXgbBagging remains the parallel detector.** In the matched CERT replay, Bagging achieved 98.72% balanced accuracy and 91.07% F1 in 14.50 s with 130.53 MB of training traffic. Sequential FedXgbCyclic achieved 98.75% and 91.29% in 35.05 s with 207.50 MB. The 99.10% threshold analysis remains retrospective.

On the independent simulated departments, Bagging achieved 77.90% balanced accuracy and 62.16% F1. The new validation-selected Cyclic configuration reached 79.56% and 61.66%. It caught more malicious days at lower precision. [Paired intervals](../results/20_investigation/paired.csv) include zero for the F1 differences. Use the [matched measurements](../results/20_investigation/comparison.csv) for costs. Study 18 below retains the earlier client configuration and timings.

[Employee access and recovery](../src/application/recovery.py) · [Hybrid TLS](../src/security/tls.py) · [OpenSSL implementation](../scripts/secure_tls.c) · [Secure demo](../src/application/demo.py) · [Security results](../results/20_investigation/security.csv)

[Final verification, directory tree and demo](19_verification/README.md) · [Overleaf ZIP](FLMAIDS-Overleaf.zip) · [Validation-only investigation](19_verification/validation_only.csv)

## Original matched evaluation · Study 18

[Full report](18_release/README.md) · [Five-page PDF](18_release/paper.pdf) · [Dashboard snapshot](18_release/dashboard.html) · [All studies and individual files](DEMO.md)

**Primary CERT result** · 900-tree Bagging, 98.72% balanced accuracy and 91.07% F1. Cyclic averaged 98.75% and 91.29%. The separate five-client simulation used 240 trees per strategy and yielded 62.16% and 62.30% F1. Use Bagging for parallel operation and lower communication cost. The updated security study uses 250 exchanges including deployment. Earlier studies below retain their historical figures and conclusions.

| Evidence | Direct files |
|---|---|
| Matched detectors | [CERT](18_release/cert.csv) · [Clients](18_release/detection.csv) · [Controls](18_release/controls.csv) · [Fresh draw](18_release/replication.csv) · [Plot](18_release/comparison.pdf) |
| Optimization | [Validation](18_release/validation.csv) · [Chosen trees](18_release/lock.json) · [Controls](18_release/control_validation.csv) · [Chosen controls](18_release/control_lock.csv) |
| Detection plots | [Four panels](18_release/curves.pdf) · [Curve points](18_release/curves.csv) · [Convergence](18_release/prefix.csv) · [Scenarios](18_release/scenarios.csv) · [Site chart](18_release/departments.pdf) · [Sites](18_release/departments.csv) |
| Uncertainty | [Mean and SD](18_release/summary.csv) · [Paired intervals](18_release/paired.csv) · [Histograms](18_release/histograms.pdf) |
| Security | [Measurements](18_release/security.csv) · [Comparison](18_release/security.pdf) · [Access](18_release/recovery.csv) · [Review outcomes](18_release/recovery.pdf) |
| LaTeX | [Source](18_release/paper.tex) · [Replacement paragraphs](18_release/manuscript.tex) · [All tables](18_release/tables.tex) · [Models](18_release/models.tex) · [TLS and policy](18_release/security.tex) |

<details>
<summary>Historical studies and source tables</summary>

## Previous review with unequal synthetic budgets

[Review and limitations](17_review/README.md) · [Print PDF](17_review/review.pdf) · [Paper tables](17_review/tables.tex) · [All files](DEMO.md)

**Keep FedXgbBagging for parallel operation.** With 900 trees each on CERT, Cyclic averaged 98.75% balanced accuracy and 91.29% F1 versus 98.72% and 91.07% for Bagging. The paired F1 difference (Bagging minus Cyclic) was −0.21 percentage points, with a 95% interval of −1.99 to +1.56. Bagging used 13.32 s and 130.53 MB per fit versus 31.06 s and 207.50 MB. On the independent clients, Bagging had higher mean recall and Cyclic had higher precision.

| Evidence | Figures and sources |
|---|---|
| Matched 900-tree CERT study | [Chart](17_review/comparison.pdf) · [Ten pairs](17_review/cert.csv) · [Paper table](17_review/models.tex) |
| Independent departments | [Validation](17_review/validation.csv) · [Test](17_review/detection.csv) · [Curves](17_review/curves.pdf) · [Points](17_review/curves.csv) |
| Seven security modes | [Cost chart](17_review/security.pdf) · [Measurements](17_review/reviewed_security.csv) · [Security tables](17_review/security.tex) |
| Session recovery | [Paired access outcomes](17_review/recovery.pdf) · [Demo and controls](17_review/README.md) |
| Uncertainty | [Means and SDs](17_review/summary.csv) · [Paired 95% intervals](17_review/paired.csv) |
| Paper corrections | [Overleaf changes](../docs/application/CORRECTIONS.md) · [Screening cells](16_audit/table_iv.csv) |

Simulated recovery reduced benign carryover by 93.21% and increased malicious days granted access by 3.7 per run. Default to withholding access when signed identity and administrator evidence are missing.

## Prior history study

[Two-page supplement](16_audit/companion.pdf) · [Full results and methodology](16_audit/README.md) · [Paper corrections](../docs/application/CORRECTIONS.md) · [Independent client datasets](../synthetic/departments/README.md)

| Comparison | Evidence |
|---|---|
| Ten-method CERT benchmark and original client study | [All methods](../docs/daily/analysis/all-methods.csv) · [900-tree primary detector](../docs/blend/README.md) · [Independent clients](14_synthetic_clients/README.md) |
| Five-site selection and controls | [Equal budget and controls](15_application/README.md) · [History validation](16_audit/validation.csv) |
| Bagging vs Cyclic | [Detection](16_audit/detection.pdf) · [Five seeds](16_audit/detection.csv) · [Fresh population](16_audit/replication.csv) |
| Security and account holds | [Transport](16_audit/transport.pdf) · [21 trials](16_audit/security.csv) · [Policy](16_audit/policy.pdf) · [Lockout audit](16_audit/holds.csv) |
| Tables, variability and graphs | [LaTeX](16_audit/tables.tex) · [Means and SDs](16_audit/summary.csv) · [Complete catalog](DEMO.md) |

CERT remains at 98.72% balanced accuracy and 91.07% F1. In the separate simulation, adding workload-adjusted activity history raised Bagging to 78.40% balanced accuracy and 60.70% F1, and Cyclic to 80.44% and 60.89%. Bagging missed more first positive days. Persistent holds affected an average of 1,906.6 benign days below the deny threshold. Human review and verified recovery remain necessary.

## Original integrated application

Five independent synthetic departments train locally and exchange serialized models over mutually authenticated TLS. The coordinator aggregates trees and redistributes the global models for local scoring. The employee gate uses the last available day-end evidence. All 21 secured application trials reproduced their model and prediction digests.

1. [Data and labeling](../synthetic/departments/README.md) · [Execution and methods](../docs/application/README.md)
2. [Screening, equal-budget and ensemble comparisons](../results/15_application/README.md) · [Model selection](../results/15_application/validation.csv)
3. [Live transport measurements](../results/15_application/security.csv) · [Employee risk tiers](../results/15_application/temporal.csv)
4. [Manuscript corrections](../docs/application/AUDIT.md) · [LaTeX](../results/15_application/tables.tex) · [Detection figure](../results/15_application/detection.pdf) · [Security figure](../results/15_application/transport.pdf)
5. [Historical studies and supplementary workloads](../results/historical/WORKFLOWS.md) · [All graphs and tables](../results/DEMO.md)

The synthetic test contains 154 malicious days among 22,094. At 120 trees, Bagging and Cyclic reached 48.86% and 38.06% F1. The validation-selected ensembles reached 50.44% and 48.04% at 240 and 480 trees. The Bagging ensemble reached 77.43% balanced accuracy and 55.32% recall. The strongest equal-budget Bagging model had higher balanced accuracy (78.81%) but lower F1. No synthetic configuration achieved both research targets.

The recommended transport keeps hybrid connections open and verifies PSK reuse after interruptions. Across three matched seeds, persistent links averaged 0.217 MB overhead, scheduled recovery 0.461 MB, PSK on every reconnect 2.902 MB and fresh hybrid connections 6.064 MB. The controller must address persistent false lockouts before operational use.

## Separate CERT reference and earlier studies

The following results cover other configurations and populations. They do not describe live application accuracy.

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

</details>
