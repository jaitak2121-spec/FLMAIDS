# Paper corrections for FLMAIDS

[Final paper replacements](#final-replacement-text-and-tables) · [Full crosswalk](AUDIT.md) · [80-cell screening check](../../results/16_audit/table_iv.csv) · [Application supplement](../../results/16_audit/companion.pdf) · [Previous comparison tables](../../results/16_audit/README.md)

Source for the original column is the supplied ten-page PDF, *Federated Learning-Based Malicious Agent Detection and Data Security*. The snapshot is the available Overleaf export. The live document was neither verified nor edited. Page numbers count from the title page. “Saved” identifies a value in a contributor artifact. It does not imply independent reproduction. [Replay differences](../team/RECONCILIATION.md) remain material.

## Detection and methodology

In paired cells B means FedXgbBagging and C means FedXgbCyclic, in that order. Rates are percentages unless shown as fractions.

| PDF location | Original paper | Repository evidence | Required edit |
|---|---|---|---|
| Abstract, Table I, Fig. 1 | AEE means both Agent Eligibility Estimation and Adaptive Encryption Engine. FedAvg/FedProx coordinator | [Demo](../../src/application/demo.py) trains Bagging. Access uses behavioral risk, with no entitlement oracle for these five sites | Define the two roles separately. Mark Fig. 1 conceptual. Describe the tree coordinator, redistribution, local scoring and four actions |
| pp. 3–5, II, IV | Screening followed by 62 features, W=14, seven LDAP silos, 70/10/20 | [Screening](../daily/primary/configuration.json) used 16 features, five clients, 40 trees, three seeds, chronological 209,182 / 37,241 / 84,029 days. [Stage 2](../team/RECONCILIATION.md) used disjoint users, 230,979 / 33,284 / 66,189 days, overlapping dates | Label both stages. Qualify causal claims because the contributor primary-PC lookup uses full history |
| Table IV, Figs. 2–3 | Central MLP FPR 3.00%. XGBoost F1 .439, department B/C F1 .163/.462 | [CSV](../daily/primary/results.csv) gives 2.9949672773567266% for MLP. The other 79 of 80 displayed metric cells match including the three F1 values | Use 2.99% when rounding once to two decimals. Retain the screening plots under their original split |
| Table II | B 30 × 7 = 210 trees, C 8 × 7 = 56 steps | [Saved best round](../aee/summary_org.json) B 30, C 42 | Distinguish maximum budget and selected checkpoint. Do not claim equal budgets or attribute the C predictions to step 56 |
| II, pp. 4–5 | Raw F1 .2834/.4275, SOC .6618/.6852, BA .0982/.1727 | Saved raw .2834158242/.4274878204, SOC .6617938876/.6852248907, BA .0981516019/.1726763546 | Retain rounding and give each cutoff its own column. 97% specificity is the validation target |
| Abstract, V, conclusion | “PR-AUC” .7391/.8028, ROC-AUC .9970/.9974 | [Saved](../aee/comparison_org.csv) AP .7391186481/.8028126982, ROC .9969667912/.9974303915. [Metric implementation](../../krish/flmaids/metrics.py) uses average precision | Rename stage-2 metric AP. Keep trapezoidal PR-AUC distinct. Attribute these scores to the submitted run |
| V and p. 8, B | 96.41% validation BA, 97.96% ROC BA alongside .6704 F1, 73.78% precision and 0.07% FPR | [Counts](../aee/summary_org.json) TP/FP/FN/TN 121/43/76/65,949 imply **80.68% alert BA**, recall 61.42%, FPR .06516%, F1 .67036 | Use 80.68% beside alert metrics. Retain 96.41% only for the separate BA cutoff. Mark 97.96% test-optimal |
| V and p. 8, C | 97.35% validation BA, 97.83% ROC BA alongside .7012 F1, 87.79% precision and 0.02% FPR | Counts 115/16/82/65,976 imply **79.18% alert BA**, recall 58.38%, FPR .02425%, F1 .70122 | Use 79.18% beside alert metrics. Retain 97.35% only for the separate BA cutoff. Mark 97.83% test-optimal |
| V, p. 8, Fig. 6 | B/C 13/14 and 14/14 insiders. C 16 false alerts, 15 false lockdown days | [Saved](../aee/table1_detection_org.csv) account counts match. [Daily policy](../aee/table4_aee_latency_org.csv) C false deny .023% and benign allow 97.09% | Separate users, alerts and risk tiers. The 197 malicious days and 65,992 benign days are the day-level denominators |
| VI, Bagging | 20.2 s fit, 66.40 ms encryption, 12.74 KB, 48.43 MB | [Archived run](../aee/table2_time_comm_org.csv) **16.5 s, 48.82 ms**, 12.74 KB, 48.43 MB | Use the archived row in full or supply the distinct run log. Do not average |
| VI, Cyclic | 16.0 s fit, 25.47 ms encryption, 3.40 KB, 6.85 MB | Archived run **10.9 s, 19.11 ms**, 3.40 KB, 6.85 MB | Same correction. These are envelope timings, separate from TLS |
| pp. 5, 9 | Table ??, Fig. ?? and Figs. ?? and ?? | IV and Figs. 2–3 cover stage 1. V covers stage 2 | Use cross-references to the correct table. Do not cite stage-1 plots for stage-2 scores |
| Primary detector absent from PDF | Stage-2 scores headline the paper | [CERT 900 trees, ten assignments](../security/target_test.csv) BA 98.72%, precision 86.01%, recall 97.50%, F1 91.07%. [Alternative](../blend/BALANCED.md) 99.10% | Add a separate chronological CERT row with validation F2 cutoffs. Label 99.10% retrospective. Keep the independent client study separate |

Alert BA = 0.5 × (TP / 197 + TN / 65,992). F1 = 2TP / (2TP + FP + FN). Neither formula recovers a different threshold's metrics.

## Security and diagrams

Table III lists first-handshake cost, total security cost and overhead for 210 updates, then access time. The [archived protocol CSV](../../hybrid_krish/results/table2_transport_protocols_comparison.csv) explicitly reports **56 Cyclic steps**. Its totals cannot replace a 210-update Bagging row. The last column gives corrections, with [new matched results](../../results/16_audit/security.csv) cited only as a separate five-site experiment.

| PDF location | Original paper | Repository evidence | Required edit |
|---|---|---|---|
| III, classical PSK | .47 ms, 9.24 ms +7.77 KB, .0297 ms | Archived .47 ms, 4.89 ms +3.40 KB, .0297 ms | Cite 56-step scope or omit unverified total |
| III, static lattice | 20.53 ms, 4,317.87 ms +1.79 MB, 20.5613 ms | Archived 20.53 ms, 1,151.43 ms +487.76 KB, 20.5613 ms | Same scope correction |
| III, VII, hybrid full | 21.32 ms, 4,483.73 ms +1,871.34 KB, 21.3511 ms | Archived 21.32 ms, 1,195.66 ms +499.02 KB, 21.3511 ms | Same scope correction. New experiment measures 190 full handshakes, 2.621 ms mean, 6.064 MB overhead |
| III, VII, hybrid PSK | 20.46 ms, 149.12 ms +68.54 KB, .0287 ms resumed, .0939 ms average | Archived 20.46 ms, 144.77 ms +64.18 KB, .0283 ms resumed, .0901 ms average. [Bagging summary](../../hybrid_krish/results/table1_fl_50_50_balanced_accuracy.csv) gives 201.62 + 27.21 = **228.83 ms**, +68.54 KB, 48.49 MB | 149.12 ms is unreconciled. Retire the 96.67% and 99.57% claims for live TLS. Even .0939 vs 21.3511 yields 99.56% at displayed precision |
| III, risk adaptive | 21.57 ms, 246.37 ms +142.84 KB, .0994 ms average, .0105 ms T1, 70.1% containment | No matching fifth protocol row. Historical B T3+T4 share 70.05%. New fixed/adaptive local times 3.46/6.88 µs, both 2.902 MB extra | Separate action allocation from prevention. Limit the adaptive comparison to local key handling |
| III, VII, Figs. 4–5 | 97.96% BA across modes, dual signatures, 7 full + 203 0-RTT PSK | [Prototype](../../hybrid_krish/flmaids/hybrid_pqtls.py) and [live TLS](../../scripts/secure_tls.c) differ. Live hybrid PSK uses X25519MLKEM768, ML-DSA-65, AES-256-GCM, 5 full + 185 resumed, .742 ms resumed, no early data | State what ran. All 21 application trials preserved matching digests within seed. Do not transfer historical test-optimal BA, dual-signature or WAN claims |
| Fig. 6, pp. 4–5 | 83.07%/83.88% latency saved | [Archived](../aee/table4_aee_latency_org.csv) .0091/.0088 ms versus .0540/.0547 ms, saved percentages reported separately | Label as historic primitive measurements. Rounded input times do not exactly reproduce reported savings |
| pp. 7–9 | Transport both future work and complete. Intel/NVIDIA environment | Local worker threads and authenticated loopback on macOS for the new results | Separate prototype, live demo and outstanding WAN, MFA and recovery validation |

### Figure and table review

The [two-page supplement](../../results/16_audit/companion.pdf) uses IEEE-style captions, ruled tables, blue/orange curves and grouped bars. [Detection](../../results/16_audit/detection.pdf) follows Figs. 2–3 with a 0–.25 ROC window, a log step axis for unequal schedules and synthetic scenarios. [Transport](../../results/16_audit/transport.pdf) follows the three-panel layout of Figs. 4–5. Run-level measurements replace the unavailable cumulative timing series. [Policy](../../results/16_audit/policy.pdf) follows Fig. 6 with two panels and explicitly measured baselines. Each has a vector PDF and a 300 dpi PNG. The tables preserve separate thresholds, populations and cost units. Historical plots retain their original design and attribution. This is a supplement, not an exact facsimile of the live Overleaf document.

## Final replacement text and tables

[Copy-ready paragraphs](../../results/17_review/manuscript.tex) · [Updated LaTeX](../../results/17_review/tables.tex) · [Rendered supplement](../../results/17_review/review.pdf) · [Seed-level data and uncertainty](../../results/17_review/README.md)

The historical table above identifies what the supplied PDF actually reported. For the final manuscript, keep historical studies explicitly labeled and insert the new experiments as separate tables. Use the following replacements in the abstract, methods, results and conclusion.

| Location | Original or previous value | Verified replacement and scope |
|---|---|---|
| Abstract, II, V, conclusion | Seven-silo AP .7391/.8028 and F1 .6704/.7012 | Matched 900-tree chronological CERT, ten assignments. B/C balanced accuracy 98.72% / 98.75%, precision 86.01% / 86.14%, recall 97.50% / 97.54%, F1 91.07% / 91.29%, PR-AUC .9880 / .9871. Keep the protocol distinct from Table V |
| II, new simulation row | Earlier Bagging 77.43% BA and 50.44% F1, later 78.40% and 60.70%. Earlier Cyclic 76.25% and 48.04%, later 80.44% and 60.89% | Final client study, five seeds, 89 Bagging inputs, 112 Cyclic inputs. BA 79.94% / 77.11%, precision 62.19% / 67.91%, recall 60.13% / 54.42%, F1 60.98% / 59.54%. Only this row uses synthetic client data |
| VI | Historical 210 vs 56 trees, conflicting timing logs | CERT B/C 13.32 ± 1.39 / 31.06 ± 1.46 s and 130.53 ± 10.34 / 207.50 ± 11.51 MB. Independent clients B/C 1.53 ± .11 / 6.51 ± .28 s and 20.88 ± .06 / 71.75 ± .49 MB. These offline costs exclude TLS and final deployment |
| III, VII and Figs. 4–5 | Claimed 96.67% security time savings and 99.57% remote latency savings | Current five-site Bagging application, 190 full handshakes vs 5 full and 185 resumed. Mean fresh handshake 4.739 ms, resumed 1.034 ms. Above-payload traffic 6.064 vs 2.902 MB. Local fixed/adaptive decision times 6.02 vs 11.46 µs on matched PSK links. No remote employee timing |
| Fig. 6 and conclusion | Daily tier percentages only | Add the [review comparison](../../results/17_review/recovery.pdf). With all eligible reviews simulated successful, carried benign blocks fell 93.21%. Malicious release rose by 11 days summed over three runs. Do not characterize all restorations as correct |

For the existing two-column project, import the standalone tables using `\input{tables.tex}` once. The table captions distinguish data sources. Use `comparison.pdf`, `curves.pdf`, `security.pdf` and `recovery.pdf` from the final review folder with the graphicx package. The standalone review document uses a separate single-column print layout. The original paper and live Overleaf project have not been changed.
