# FLMAIDS research results

## Latest comparison · Study 20

[Results and figures](../../results/20_investigation/README.md) · [Paper PDF](../../results/20_investigation/paper.pdf) · [Overleaf ZIP](../../results/20_investigation/Overleaf.zip) · [MAIDS comparison](../../results/20_investigation/maids.csv) · [Five departments](../../synthetic/departments/README.md) · [Three independent replications](../../synthetic/replications/README.md)

**FedXgbBagging remains the parallel detector.** In the matched CERT replay, Bagging achieved 98.72% balanced accuracy and 91.07% F1 in 14.50 s with 130.53 MB of training traffic. Sequential FedXgbCyclic achieved 98.75% and 91.29% in 35.05 s with 207.50 MB. The 99.10% threshold analysis remains retrospective.

On the independent simulated departments, Bagging achieved 77.90% balanced accuracy and 62.16% F1. The new validation-selected Cyclic configuration reached 79.56% and 61.66%. It caught more malicious days at lower precision. [Paired intervals](../../results/20_investigation/paired.csv) include zero for the F1 differences. Use the [matched measurements](../../results/20_investigation/comparison.csv) for costs. Study 18 below retains the earlier client configuration and timings.

[Employee access and recovery](../../src/application/recovery.py) · [Hybrid TLS](../../src/security/tls.py) · [OpenSSL implementation](../../scripts/secure_tls.c) · [Secure demo](../../src/application/demo.py) · [Security results](../../results/20_investigation/security.csv)

## Original matched evaluation · Study 18

[Full report](../../results/18_release/README.md) · [Five-page PDF](../../results/18_release/paper.pdf) · [Dashboard snapshot](../../results/18_release/dashboard.html) · [All studies and individual files](../../results/DEMO.md)

**Primary CERT result** · 900-tree Bagging, 98.72% balanced accuracy and 91.07% F1. Cyclic averaged 98.75% and 91.29%. The separate five-client simulation used 240 trees per strategy and yielded 62.16% and 62.30% F1. Use Bagging for parallel operation and lower communication cost. The updated security study uses 250 exchanges including deployment. Earlier studies below retain their historical figures and conclusions.

| Evidence | Direct files |
|---|---|
| Matched detectors | [CERT](../../results/18_release/cert.csv) · [Clients](../../results/18_release/detection.csv) · [Controls](../../results/18_release/controls.csv) · [Fresh draw](../../results/18_release/replication.csv) · [Plot](../../results/18_release/comparison.pdf) |
| Optimization | [Validation](../../results/18_release/validation.csv) · [Chosen trees](../../results/18_release/lock.json) · [Controls](../../results/18_release/control_validation.csv) · [Chosen controls](../../results/18_release/control_lock.csv) |
| Detection plots | [Four panels](../../results/18_release/curves.pdf) · [Curve points](../../results/18_release/curves.csv) · [Convergence](../../results/18_release/prefix.csv) · [Scenarios](../../results/18_release/scenarios.csv) · [Site chart](../../results/18_release/departments.pdf) · [Sites](../../results/18_release/departments.csv) |
| Uncertainty | [Mean and SD](../../results/18_release/summary.csv) · [Paired intervals](../../results/18_release/paired.csv) · [Histograms](../../results/18_release/histograms.pdf) |
| Security | [Measurements](../../results/18_release/security.csv) · [Comparison](../../results/18_release/security.pdf) · [Access](../../results/18_release/recovery.csv) · [Review outcomes](../../results/18_release/recovery.pdf) |
| LaTeX | [Source](../../results/18_release/paper.tex) · [Replacement paragraphs](../../results/18_release/manuscript.tex) · [All tables](../../results/18_release/tables.tex) · [Models](../../results/18_release/models.tex) · [TLS and policy](../../results/18_release/security.tex) |

<details>
<summary>Historical studies and source tables</summary>

## Previous review with unequal synthetic budgets

[Review and limitations](../../results/17_review/README.md) · [Print PDF](../../results/17_review/review.pdf) · [Paper tables](../../results/17_review/tables.tex) · [All files](../../results/DEMO.md)

**Keep FedXgbBagging for parallel operation.** With 900 trees each on CERT, Cyclic averaged 98.75% balanced accuracy and 91.29% F1 versus 98.72% and 91.07% for Bagging. The paired F1 difference (Bagging minus Cyclic) was −0.21 percentage points, with a 95% interval of −1.99 to +1.56. Bagging used 13.32 s and 130.53 MB per fit versus 31.06 s and 207.50 MB. On the independent clients, Bagging had higher mean recall and Cyclic had higher precision.

| Evidence | Figures and sources |
|---|---|
| Matched 900-tree CERT study | [Chart](../../results/17_review/comparison.pdf) · [Ten pairs](../../results/17_review/cert.csv) · [Paper table](../../results/17_review/models.tex) |
| Independent departments | [Validation](../../results/17_review/validation.csv) · [Test](../../results/17_review/detection.csv) · [Curves](../../results/17_review/curves.pdf) · [Points](../../results/17_review/curves.csv) |
| Seven security modes | [Cost chart](../../results/17_review/security.pdf) · [Measurements](../../results/17_review/reviewed_security.csv) · [Security tables](../../results/17_review/security.tex) |
| Session recovery | [Paired access outcomes](../../results/17_review/recovery.pdf) · [Demo and controls](../../results/17_review/README.md) |
| Uncertainty | [Means and SDs](../../results/17_review/summary.csv) · [Paired 95% intervals](../../results/17_review/paired.csv) |
| Paper corrections | [Overleaf changes](../../docs/application/CORRECTIONS.md) · [Screening cells](../../results/16_audit/table_iv.csv) |

Simulated recovery reduced benign carryover by 93.21% and increased malicious days granted access by 3.7 per run. Default to withholding access when signed identity and administrator evidence are missing.

## Prior history study

[Two-page supplement](../../results/16_audit/companion.pdf) · [Full results and methodology](../../results/16_audit/README.md) · [Paper corrections](../../docs/application/CORRECTIONS.md) · [Independent client datasets](../../synthetic/departments/README.md)

| Comparison | Evidence |
|---|---|
| Ten-method CERT benchmark and original client study | [All methods](../../docs/daily/analysis/all-methods.csv) · [900-tree primary detector](../../docs/blend/README.md) · [Independent clients](../../results/14_synthetic_clients/README.md) |
| Five-site selection and controls | [Equal budget and controls](../../results/15_application/README.md) · [History validation](../../results/16_audit/validation.csv) |
| Bagging vs Cyclic | [Detection](../../results/16_audit/detection.pdf) · [Five seeds](../../results/16_audit/detection.csv) · [Fresh population](../../results/16_audit/replication.csv) |
| Security and account holds | [Transport](../../results/16_audit/transport.pdf) · [21 trials](../../results/16_audit/security.csv) · [Policy](../../results/16_audit/policy.pdf) · [Lockout audit](../../results/16_audit/holds.csv) |
| Tables, variability and graphs | [LaTeX](../../results/16_audit/tables.tex) · [Means and SDs](../../results/16_audit/summary.csv) · [Complete catalog](../../results/DEMO.md) |

CERT remains at 98.72% balanced accuracy and 91.07% F1. In the separate simulation, adding workload-adjusted activity history raised Bagging to 78.40% balanced accuracy and 60.70% F1, and Cyclic to 80.44% and 60.89%. Bagging missed more first positive days. Persistent holds affected an average of 1,906.6 benign days below the deny threshold. Human review and verified recovery remain necessary.

## Original integrated application

Five independent synthetic departments train locally and exchange serialized models over mutually authenticated TLS. The coordinator aggregates trees and redistributes the global models for local scoring. The employee gate uses the last available day-end evidence. All 21 secured application trials reproduced their model and prediction digests.

1. [Data and labeling](../../synthetic/departments/README.md) · [Execution and methods](../../docs/application/README.md)
2. [Screening, equal-budget and ensemble comparisons](../../results/15_application/README.md) · [Model selection](../../results/15_application/validation.csv)
3. [Live transport measurements](../../results/15_application/security.csv) · [Employee risk tiers](../../results/15_application/temporal.csv)
4. [Manuscript corrections](../../docs/application/AUDIT.md) · [LaTeX](../../results/15_application/tables.tex) · [Detection figure](../../results/15_application/detection.pdf) · [Security figure](../../results/15_application/transport.pdf)
5. [Historical studies and supplementary workloads](../../results/historical/WORKFLOWS.md) · [All graphs and tables](../../results/DEMO.md)

The synthetic test contains 154 malicious days among 22,094. At 120 trees, Bagging and Cyclic reached 48.86% and 38.06% F1. The validation-selected ensembles reached 50.44% and 48.04% at 240 and 480 trees. The Bagging ensemble reached 77.43% balanced accuracy and 55.32% recall. The strongest equal-budget Bagging model had higher balanced accuracy (78.81%) but lower F1. No synthetic configuration achieved both research targets.

The recommended transport keeps hybrid connections open and verifies PSK reuse after interruptions. Across three matched seeds, persistent links averaged 0.217 MB overhead, scheduled recovery 0.461 MB, PSK on every reconnect 2.902 MB and fresh hybrid connections 6.064 MB. The controller must address persistent false lockouts before operational use.

## Separate CERT reference and earlier studies

The following results cover other configurations and populations. They do not describe live application accuracy.

## Primary detector · 900-tree blend

**98.72% balanced accuracy, 86.01% precision, 97.50% recall and 91.07% F1.** Across both security approaches, all 40 training runs on the original ten seeds preserved the locked predictions. Persistent A/B training averaged 13.69/13.44 s with 139.83 MB. Both paired timing intervals include zero. Use persistent hybrid TLS, verified PSK on reconnect and a separate adaptive employee access gate.

**The primary model exceeded 97% balanced accuracy in 9 of 10 runs** (mean 98.72%, sample SD 1.07 percentage points). The separate 99.10% result uses a different threshold rule on the same previously examined days. [Balanced comparison and limitations](../blend/BALANCED.md) · [Per-run counts and scores](../blend/balanced_audit.csv)

[Matched results and graph](../blend/README.md) · [LaTeX](../blend/table.tex) · [Statistics](../blend/summary.csv)

[Reproduction and audit](METHODS.md) · [Frozen configuration](lock.json) · [Per-seed models](models.csv) · [Statistical estimates](summary.csv) · [LaTeX tables](tables.tex) · [Figure index](FIGURES.md)

**The 90-tree model is the efficiency reference.** The reference 120-tree Bagging model achieved the highest mean federated balanced accuracy of the three new federated fits. The selected configuration reduced fit time from 1.508 to 0.720 seconds and exchanged 44.7% fewer model bytes. Persistent mutual hybrid TLS averaged .700 seconds in the separate live FL harness. Employee key derivation changed mean request latency by .038 µs and produced identical actions. The evidence favors a shared TLS policy for departments and adaptive employee enforcement.

## 1. Dataset and evaluation

The decision is whether a completed active CERT r4.2 account-day contains a same-account malicious event. We trained through October 2010, validated during November–December and scored 2011. The 244 positive and 83,785 benign days remain intact. Always predicting benign would be 99.710% accurate with 50% balanced accuracy and zero recall. Balanced accuracy gives equal weight to sensitivity and specificity. We retained all difficult cases and natural prevalence.

Ten new seeded assignments distribute whole departments across five clients. Account history may cross dates. No account-day repeats. The [methodology](METHODS.md) details official-key verification, train-only scaling, causal features and test-free selection. Earlier experiments already used this test period. A prespecified February-onward sensitivity slice overlaps it. Neither analysis is a fresh external validation.

## 2. Baselines

The pooled XGBoost control scored best on detection but requires central access to training records. It is a MAIDS-inspired reference with the same inputs, calendar, weighting and score calibration. The [earlier integrated comparison](../team/MODELS.md) retains FedAvg, FedProx, FedNova, FedAdam, FedYogi, FedTree, centralized MLP and autoencoder controls. Their thresholds, seeds and timing scopes differ. We did not mix them into the new paired estimates.

The pooled reference and federated controls use positive weight five during training. At its locked cutoff it detected 235 of 244 malicious test days and misclassified eight benign days. The reference uses the same training window as the federated models. It requires the central trainer to see the five departments’ training rows.

## 3. FedXgbCyclic and FedXgbBagging

Each 120-tree federated model processes 24 passes over the combined local rows. Cyclic passes the updated model between clients serially. Bagging fits five updates in parallel against one common model. The original learning rate is .4 per Cyclic step and .4/5 per Bagging tree. Below, numbers are seed means, with sample SD where indicated. All threshold-dependent metrics within a row use the same validation-calibrated rule.

| Model | Accuracy % | Balanced % | Precision % | Recall % | F1 % | PR-AUC | ROC-AUC | FPR % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Central | 99.980 | 98.15 ± 0 | 96.71 | 96.31 | 96.51 ± 0 | .9953 | .99998 | .0095 |
| Cyclic | 99.776 | 91.96 ± 9.41 | 69.06 | 84.10 | 75.12 ± 22.39 | .8410 | .96597 | .1784 |
| Bagging | 99.918 | 94.81 ± 2.63 | 84.93 | 89.67 | 86.75 ± 5.52 | .9470 | .99970 | .0520 |
| Selected Bagging | 99.921 | 94.61 ± 2.14 | 85.24 | 89.26 | 86.91 ± 4.91 | .9479 | .99972 | .0485 |

| Model | FL rounds or steps | Trees | Fit s | Batch inference ms | Peak RSS MB | Model kB | Exchange MB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Central | 0 | 120 | 1.707 ± .035 | 56.04 | 1,005 | 165.2 | 0 |
| Cyclic | 120 steps | 120 | 2.535 ± .149 | 51.96 | 1,015 | 152.7 | 20.42 |
| Bagging | 24 rounds | 120 | 1.508 ± .105 | 60.11 | 1,023 | 194.7 | 16.30 |
| Selected Bagging | 18 rounds | 90 | .720 ± .068 | 45.70 | 1,029 | 145.6 | 9.02 |

On validation at the common F1 rule, the controls scored 89.62% balanced accuracy and 78.71% F1 for Cyclic and 91.92% and 85.37% for parallel Bagging. These results, training cost and five-client parallelism supported proceeding with Bagging before the final test replay.

At equal tree count, Bagging was faster on 10/10 seeds. It led on balanced accuracy on 8/10 and F1 on 9/10. Its paired time difference was −1.027 s (95% interval −1.121 to −.933). Its balanced accuracy difference was +2.85 percentage points (−2.56 to +8.26). Cyclic had a smaller original model and faster batch inference. Its seed 239 raw validation AP fell from .496 at tree 10 to .009 at 60. Test F1 was .136. We retained it. Excluding that seed from both only as a sensitivity check gives 94.90% versus 95.42% balanced accuracy and 81.96% versus 87.02% F1 for Cyclic and Bagging. The evidence favors the parallel architecture on speed. It does not establish universal detection superiority.

![Learning curves](learning.png)

## 4. Optimization

[Two-seed screen](screen.csv) · [Every validation result](validation.csv) · [Repeated finalists](frontier.csv) · [Validation curves](learning.csv)

We screened 20 designs with 16–116 features, 90–150 trees, depths 3–6 and alternative shrinkage, class weights, regularization and leaf constraints. Candidate 18, candidate 19 and the richer 116-feature candidate 16 joined the original control for ten-seed validation. Features from Krish and Anurag were restricted to causal fields. The 116-feature F2 option reached 96.63% validation balanced accuracy at 70.32% precision. The 90-tree F2 rule scored 95.67% at 76.99% precision. Both violated the mean precision floor of 85% and FPR cap of .05%. The selected validation F1 rule achieved 92.30% balanced accuracy, 88.82% precision, .0461% FPR and 86.56% F1. Validation averages do not guarantee any specific seed or future operating point.

The [unconstrained frontier](frontier.csv) includes F2 rules rejected by the operational constraints. Candidate 18 with F1 had the highest eligible mean of balanced accuracy and F1 within the time, size and exchange caps. Its selection was frozen before test scoring. The [budget sweep through 600](../final/validation_sweep.csv) is historical. See the [new budget plot](trees.png) for the joint screen. Different settings vary together, so the screen cannot establish individual causal effects.

![Trade-offs](pareto.png)

## 5. Selected model

A single 90-tree histogram ensemble uses 48 features, depth 5, nominal rate .55 (.11 per tree), positive weight 5, minimum child weight 1, lambda 1, base score .5, full sampling, EWMA .75 and per-seed validation F1 cutoffs. The [lock](lock.json) contains the two calibration thresholds for every seed. The optimized merger matched the original Flower checkpoint bytes on all ten refits.

Relative to original Bagging, average fit time fell 52.2%, model size 25.2%, exchange 44.7% and batch inference 24.0%. Process RSS was slightly higher. Balanced accuracy changed by −.20 percentage points (95% interval −1.85 to +1.45) and F1 by +.16 (−2.07 to +2.39). These small differences do not show improved detection. The selected model averaged 217.8 true positives, 40.6 false positives, 26.2 misses and 83,744.4 true negatives. On the overlapping February-onward slice, balanced accuracy was 94.74% and F1 was 85.92%.

The 97% balanced and 90% F1 targets remain unmet by this efficient model. The [primary 900-tree blend](../security/target_test.csv) averaged 98.72% balanced accuracy and 91.07% F1 on ten different seeds. Its [three-seed persistent trial](../team/transport.csv) averaged 19.69 s and 135.65 MB. The matched 900-tree transport follow-up is linked above.

For the selected model, the 95% seed interval for balanced accuracy was 93.08–96.14%. Scenario recall averaged 74.38%, 90.66% and 50.00% for scenarios 1–3. The denominators were 16, 226 and 2. Scenario 3 remains particularly uncertain. Overall recall counts all 244 positives, so the second scenario dominates that metric. The model's pooled-day estimate should travel with the [client distributions](clients.csv).

[Retrospective early stopping](early_stopping.csv) simulated stopping at three validation AP checkpoints without improvement. The 90-tree fits reached the stop condition or budget after 79 trees on average. This post-lock exercise uses logged training prefixes. The timed security arm always trained 90. The [lower-rate Cyclic diagnostic](cyclic_sensitivity.csv) raised validation AP from .829 to .909 and F1 from .787 to .852 with rate .08 on ten seeds. This result indicates learning-rate sensitivity. The locked Cyclic comparison describes the original .4 implementation. A separately locked comparison of tuned Cyclic on new data would improve the evidence. Both primary controls used the same CPU allocation ceiling. Only one client can train at each Cyclic step. Client training data for seed 239 varied from 8,505 to 56,242 days, and the smallest department group updated last in each cycle.

Paired sign-flip tests adjusted for 13 comparisons gave p=.0254 for the selected versus original Bagging fit-time difference and p=1.0 for their balanced accuracy difference. The [summary](summary.csv) gives all interval endpoints, medians, p95 and adjusted probabilities.

## 6. Static and risk-adaptive hybrid protection · 90-tree study

**Use persistent hybrid TLS and resume when reconnecting.** Keep a separate employee gate with fixed AES-256-GCM session encryption unless tier-specific keys are explicitly required. The tested alternatives do not change department authentication based on individual risk.

[Transport runs](transport.csv) · [Component samples](components.csv) · [Access replay](access.csv) · [Security assumptions](METHODS.md#transport-policy-and-trust-boundary)

Every arm delivered the same ordered model payloads, recovered the locked checkpoint byte for byte and reproduced the same test predictions. Thus all arms share 94.61% balanced accuracy and 86.91% F1. These are independent runs of the same 90-tree training job. Section 3 timed in-memory fits. This section timed two processes over loopback. Subtracting the two mixes timing scopes.

| Arm | Connection | FL s ± SD | MB | Full / PSK ms | Write / read CPU ms | Peak MB | CPU % |
|---|---|---:|---:|---:|---:|---:|---:|
| S0 | Plain local | .711 ± .092 | 10.011 | — | — | 1,436 | 313 |
| S1 | Classical persistent | .688 ± .073 | 10.039 | 1.58 / — | 7.81 / 12.34 | 1,400 | 319 |
| S2 | Lattice persistent | .680 ± .087 | 10.185 | 3.35 / — | 7.73 / 12.13 | 1,400 | 324 |
| A1 | Hybrid fresh | .764 ± .083 | 12.872 | 2.68 / — | 7.81 / 12.44 | 1,432 | 330 |
| A2 | Hybrid persistent | .700 ± .086 | 10.185 | 3.95 / — | 7.88 / 12.22 | 1,444 | 319 |
| A3 | Hybrid reconnect | .724 ± .090 | 11.435 | 3.78 / .575 | 7.83 / 14.41 | 1,399 | 321 |
| B1 | Hybrid persistent | .696 ± .083 | 10.185 | 3.73 / — | 7.90 / 12.08 | 1,406 | 320 |
| B2 | Hybrid reconnect | .719 ± .070 | 11.435 | 3.93 / .573 | 7.77 / 14.09 | 1,402 | 321 |

B1 minus A2 averaged −3.73 ms (95% interval −11.40 to +3.94). B2 minus A3 averaged −5.13 ms (−41.02 to +30.76). There is no conclusive A/B speed winner. Employee risk is applied at L1 only, so these differences measure run noise. In the two reconnect arms all 1,700 expected ticket resumptions were verified, 85 per seed per arm. A3 handshake time fell about 85% relative to the first full handshake within that arm. Its total training time fell only 5.2% versus A1 and exceeded A2 by 24.1 ms and 1.249 MB. These are loopback estimates.

The shared Mac had visible Spotlight and iCloud activity during some trials. The precheck read exactly zero in 21 of 80 trials, so it cannot establish idle conditions. Retaining only pairs with positive CPU prechecks gives −8.84 ms persistent (7 pairs) and −.58 ms resumed (8 pairs). The full results remain primary. No exclusive-host or precise cipher-speed ranking is justified.

Individual first-tree AES-256-GCM operations averaged 1.29 µs encrypt and 1.12 µs decrypt. ML-KEM-768 encapsulation and decapsulation averaged 13.79 and 20.07 µs. ML-DSA-65 signing and verification averaged 521.58 and 104.99 µs. These microbenchmarks are separate from software TLS read/write CPU and complete FL time.


### Employee decisions with matched encryption controls

| Policy | Mean access µs ± SD | Malicious days denied | False denials | Benign challenges |
|---|---:|---:|---:|---:|
| Simulated allow-all | 4.411 ± .167 | 0 | 0 | 0 |
| A + employee gate E5 | 4.856 ± .236 | 217.8 | 40.6 | 47.6 |
| B + employee gate E6 | 4.894 ± .185 | 217.8 | 40.6 | 47.6 |

E5 and E6 matched every action and challenge on 840,290 paired account-days. E6 added .038 µs on average (95% paired interval −.215 to +.292). The static control removes enforcement, so the difference in blocked requests comes from enforcing the employee gate. Simulated challenges included 65.6 prompts per window. We count benign prompts as potentially unnecessary. The experiment cannot tell which prompts an actual security team would judge necessary. A separate key for monitored requests may serve a key-management requirement. This replay shows no extra detection benefit.

![Employee outcomes](access.png)

For the shared payload stream, mean benign challenges were 47.6 of 83,785 benign days, and mean missed malicious days were 26.2 of 244. Access latency rose by .445 µs from allow-all to E5. This is the local cost of the whole policy change. All matched transport contrasts had adjusted p=1 for the A/B comparisons, including both connection schedules.

## 7. Comparison with published MAIDS

Gupta et al. published *MAIDS: malicious agent identification-based data security model for cloud environments* in Cluster Computing (2024). The [original MAIDS paper](https://link.springer.com/article/10.1007/s10586-023-04263-9) was checked against the supplied PDF, especially Sections 7.1–7.4 and Tables 3–4 on printed page 6181. The abstract and Table 4 agree. Table 3 lists 95.30% recall instead of 95.50%. We preserve the published F1 without recomputing it from possibly differently averaged quantities.

| Evidence | Accuracy % | Precision % | Recall % | F1 % |
|---|---:|---:|---:|---:|
| MAIDS abstract and Table 4 | 95.55 | 95.30 | 95.50 | 95.20 |
| Centralized adaptation on our days | 99.98 | 96.71 | 96.31 | 96.51 |
| Selected FLMAIDS on our days | 99.92 | 85.24 | 89.26 | 86.91 |

MAIDS uses an extended CERT r4.2 scenario with 10,000 agents, malicious, non-malicious and unknown categories, eligibility checks and centralized XGBoost based on live and historical agent details. Its reported hardware uses two Xeon Silver 4114 processors and 128 GB on Ubuntu. Our experiment scores binary completed account-days with returning users, behavioral histories, departmental training and a time-based split on an Apple M2. The extension, exact records, class mix and original split were unavailable. We cannot reproduce MAIDS exactly or compare absolute compute costs. Published accuracy is numerically lower than ours, but our selected federated precision, recall and F1 are also numerically lower. Neither establishes superiority. The paper's accuracy must not be compared with our balanced accuracy.

MAIDS uses AEE to mean **Agent Eligibility Estimation**. The contributor workflow also uses AEE for an **Adaptive Encryption Engine**. The present study separates employee eligibility and encryption from the post-quantum interdepartmental transport. The MAIDS reference does not supply a comparable measured federated TLS arm.

## 8. Integrated architecture

![Proposed architecture](architecture.png)

Five trusted local trainers send trees to a trusted server. It assembles and returns a global model. Employees receive a local day-end risk decision. The design prioritizes persistent hybrid mutual TLS, verified resumption after interruptions and separate adaptive access decisions. An employee's score cannot degrade the protection of a department link. The administrator and MFA flows are simulated.

## 9. Limitations and next study

The study is retrospective, on synthetic data and shared hardware. Ten assignments of the same test days are not ten independent populations. A small number of scenario days can dominate subgroup rates. Seed intervals reflect partition and timing variation. Estimated peak RSS includes the Python runtime, shared libraries and caches. The aggregator sees individual trees. There is no secure aggregation, malicious-client defense or formal guarantee of privacy. Employee requests and review outcomes are synthetic. A real deployment would need independent data, prospective incident labels, WAN tests, managed credentials, durable replay protection and genuine authentication outcomes. No production-readiness claim is made.

## Verification

All 111 tests passed in the measured environment, including 102 main tests, five contributor workflow tests and four isolated hybrid checks. Security checks cover peer trust, wrong identities and suites, tampered authenticated ciphertext and signatures, sequence replay, ticket expiry and rotation, single-use approvals, denial, resource restrictions and revocation. Rotation invalidates a ticket context. The harness has no online CRL or OCSP service. Read [the threat model](METHODS.md#transport-policy-and-trust-boundary) before interpreting the result.

## Paper files

Use [tables.tex](tables.tex) for the short tables and [the figure gallery](FIGURES.md) for the 18 raster and vector pairs. The model rows include accuracy, balanced accuracy, precision, recall, F1, AUC, error counts, inference time, peak memory, storage and communication. The transport rows include paired timing, CPU, handshake counts and volume. For all ten partitions, see the [summary with standard deviations and confidence intervals](summary.csv).

</details>
