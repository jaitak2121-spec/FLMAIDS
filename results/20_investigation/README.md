# FLMAIDS | Detection and secure delivery

[Six-page supplement](paper.pdf) · [Overleaf ZIP](Overleaf.zip) · [Manuscript text](manuscript.tex) · [Tables](tables.tex) · [MAIDS comparison](maids.csv) · [Protocol](PROTOCOL.md) · [Dashboard](dashboard.html)

**Keep FedXgbBagging for parallel deployment experiments.** It uses less training time and communication in every pair, has higher precision on the independent clients and retains its previous model. Cyclic catches more malicious days, with a smaller client checkpoint and slightly faster batch scoring. Prefer testing Cyclic if missing a day matters more than the extra alerts and serial training. We found no configuration that improved balanced accuracy, precision, recall and F1 together.

## Matched results

Rates in percent. [All metrics and costs](comparison.csv) · [Sample SD and 95% intervals](summary.csv) · [Paired comparisons](paired.csv) · [Model tables](models.tex) · [Prior study](../18_release/README.md)

| Study | Method | Accuracy | Balanced | Precision | Recall | F1 | Fit s | Payload MB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| [CERT](cert.csv) | Bagging | 99.942 | 98.72 | 86.01 | 97.50 | 91.07 | 14.50 | 130.53 |
| CERT | Cyclic | 99.944 | 98.75 | 86.14 | 97.54 | 91.29 | 35.05 | 207.50 |
| [Five departments](detection.csv) | Bagging | 99.525 | 77.90 | 70.28 | 55.97 | 62.16 | 1.79 | 23.21 |
| Five departments | Cyclic | 99.486 | 79.56 | 65.26 | 59.35 | 61.66 | 3.84 | 44.19 |
| [New employees](replication.csv) | Bagging | 99.535 | 77.51 | 74.22 | 55.15 | 62.95 | reused | reused |
| New employees | Cyclic | 99.501 | 78.57 | 69.42 | 57.34 | 62.27 | reused | reused |

![Detection, training and communication](comparison.png)

[PR and ROC panels](curves.pdf) · [CERT points](cert_curves.csv) · [Client points](curves.csv) · [Vector comparison](comparison.pdf). Full-domain trapezoidal areas are calculated per run before averaging. Matched Bagging minus Cyclic F1 differences in percentage points were −0.21 [−1.99, 1.56] on CERT, +0.50 [−1.87, 2.87] on the original clients and +0.68 [−0.47, 1.83] across three new population means. Student intervals quantify variation across paired units without multiplicity adjustment. They cannot establish equivalence.

**Cost scope.** Same-fit timings and digests appear beside each score. CERT has 900 trees, six probability components and 10 paired assignments. All 20 rows reproduced study 18 exactly except time and memory. No CERT retuning. The recipe was originally developed for Bagging. Training traffic uses JSON for CERT Bagging and UBJ for Cyclic, confounding protocol and encoding. Both synthetic strategies use UBJ, two 120-tree models and five paired seeds. Fit excludes feature creation, calibration, validation scoring, deployment and TLS. CERT includes matrix construction. Inference counts deserialization and batch scoring, plus averaging on clients. Peak shared-process RSS sampled at 10 ms includes cached allocations. Decimal MB and kB. Concurrent jobs on one Apple Silicon host limit timing generalization.

## Why independent detection is harder

The observations support several mechanisms. They cannot quantify a single cause because labels, input distributions, budgets and decision rules differ across studies.

1. **Overlapping intent.** [Post-prediction diagnostics](overlap.csv) reconstructed the unchanged generator's observation stream after validating prediction digests. Just 602 of 21,940 benign days were legitimate bulk work. These generated 34.6 of 37.2 mean Bagging false alerts (93.0%) and 44.8 of 51.0 Cyclic false alerts (87.8%). Bagging detected 22.8 of 68 low-intensity incident days versus 63.4 of 86 high-intensity days, split at the generator's theoretical malicious median. Hidden state never enters training or calibration.
2. **Missing early evidence.** [First positive days](errors.csv) numbered 61, compared with 93 subsequent positives. Bagging recalled 28.20% versus 74.19% and Cyclic 31.48% versus 77.63%. Mail incidents were hardest at 39.53% and 44.19%. The daily counts lack intent, detailed destinations and prior authorization. [Feature distributions](distributions.csv) show 88.31% of malicious email counts fell at or below the benign 95th percentile.
3. **Heterogeneity and imbalance.** [Data audit](quality.csv) found 506 distinct accounts, 133,716 unique days and no missing fields. The training, validation and test prevalences were .685%, .782% and .697%. The all-benign test accuracy is 99.30%. CERT test prevalence is even lower at .290%, so prevalence alone cannot explain this gap. HR recall was 63.33% for Bagging and Finance 38.82%, on only 12 and 17 positives. Shift work, month-end workload and scenario mixtures vary by site. Paired session and device columns encode redundant counts.
4. **Training distribution.** [Pooled diagnostic](pooled.csv) gave 67.92% and 69.31% F1 using the selected Bagging and Cyclic recipes with mean shrinkage. Each pooled tree sees more data. The remaining gap to CERT is substantial and cannot be attributed to federation alone.
5. **Model choices.** Both strategies retained the 111-input profile. Best validation objectives were .7324/.7316 with the profile, .7166/.7117 with 51 alternative inputs and .7223/.7229 with all 162. Validation-only [group permutations](importance.csv) lowered PR-AUC most for joint activity (.209/.157) and repeated workload (.113/.123). Correlated inputs can substitute for one another.

[Department metrics](site_means.csv) · [Individual runs](departments.csv) · [Site plot](clients.pdf) · [Confusion matrices](confusion.pdf) · [Importance and errors](diagnostics.pdf)

## Changes and external check

The [search](validation.csv) gave each strategy the same component and pair counts. The [lock](lock.json) preserves the selections and original file hashes. Bagging kept depths 3 and 5, positive weights 2 and 10 and equal contributions. Cyclic chose depth 4 for both, weights 1 and 5, rates .12 and .08 and square-root training-size scaling for its second component. Both selected one local tree per visit. Relative to the original Cyclic model, balanced accuracy rose 1.02 points and recall 2.08, while precision fell 3.31 and F1 fell .63. For a controlled local-step comparison paired with component 0, replacing option 5 with two local trees (option 3) changed validation objective from .7037 to .7104 for Bagging and .7128 to .7057 for Cyclic.

The [three new populations](../../synthetic/replications/README.md) were generated with the same rules as the [frozen clients](../../synthetic/departments/README.md). [Population means](population_means.csv) show the new Cyclic F1 trailed the old one in all three, averaging 62.27% versus 62.80%. Keep the old Cyclic run as a distinct baseline. Earlier windows are retrospective. New employees from one simulator do not establish workplace validity.

## Security and application

[Security table](security.tex) · [Runs](security.csv) · [Plots](transport.pdf) · [Recovery](recovery.csv) · [Implementation](../../src/security/tls.py) · [OpenSSL](../../scripts/secure_tls.c) · [Worker exchange](../../src/application/demo.py) · [Access control](../../src/application/recovery.py)

Five trusted local clients used hybrid TLS 1.3, X25519 + ML-KEM-768, ML-DSA-65 authentication on full handshakes and AES-256-GCM. All 21 application trials verified models, scores and cutoffs, with identical transcripts and decisions per seed. Fresh versus resumed mean handshake time was 4.534 versus 1.429 ms. At equal reconnect frequency, extra traffic fell from 7.972 to 3.775 MB. FL wall time was 2.461 versus 2.583 seconds, so faster reconnection did not yield faster training in this sample. Persistent links used .228 MB extra. Matched fixed/adaptive employee processing took 6.43/11.33 µs with the same outcomes. Use persistent connections with verified resumption after interruptions. No early model data.

The seed-17 demo verified all five workers, 48 parallel rounds, ten final deliveries, five full and 20 resumed handshakes. It raised 122 alerts including 87 of 154 positives. The default withheld access after revocation without proof. Successful simulated approvals reduced prior benign holds from 1,583.7 to 175.0 days across three runs on average, increasing malicious days released from 42.7 to 45.7. No live MFA or independent entitlement provider was tested. Trusted worker threads shared one process. Encryption does not remove risks from model disclosure or endpoint compromise.

## Reproduce and cite

After [setup](../19_verification/README.md), run `FLMAIDS_OUTPUT=results/20_investigation bash scripts/flmaids.sh`. Run `bash scripts/repeat_investigation.sh` to write a new isolated study using archived CERT records by default. Add `--with-cert` only with the licensed inputs and private caches. [Source](../../src/investigation/search.py) · [Tests](../../tests/test_investigation.py)

See the [paper crosswalk](maids.csv) and [earlier PDF audit](../../docs/application/CORRECTIONS.md). MAIDS Table 4 reports ordinary accuracy 95.55% and recall 95.50%, but Table 5 lists recall 95.30%. The extended agent-level protocol cannot rank these day-level detectors. Request permissions, historically confirmed leak counts and independently verified access limits are potential additions only if timestamped before the decision. Never use the answer key as a predictor. The supplied Overleaf export was reviewed. The downloadable supplement contains replacement text and data-derived figures, without editing the live project.
