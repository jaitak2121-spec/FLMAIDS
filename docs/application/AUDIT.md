# Manuscript and repository crosswalk

[Exact discrepancies and required edits](CORRECTIONS.md) · [Subsequent feature and lockout study](../../results/16_audit/README.md)

Reviewed the supplied ten-page *Federated Learning-Based Malicious Agent Detection and Data Security* PDF. This audit applies to the submitted PDF snapshot. It does not certify subsequent Overleaf edits. The invitation and source PDF remain private.

## What belongs together

| Manuscript location | Evidence and resolution |
|---|---|
| Abstract, introduction and Table I | The paper uses AEE for both Agent Eligibility Estimation and Adaptive Encryption Engine. Spell out eligibility and encryption separately. The synthetic account-day records have no verified entitlement or authorization oracle. Report behavioral detection and policy simulation only. |
| Fig. 1, pp. 2–3 and Algorithm 1 | The supplied image shows FedAvg/FedProx and XGBoost/MLP alternatives. Sections III–IV actually select federated trees. Use the image as a conceptual overview. In the running system five local workers train trees, a trusted coordinator appends updates, then workers score the redistributed model. Neural aggregation is a screening control. The employee gate has four outcomes. No remote employee TLS endpoint was evaluated. |
| Figs. 2–3 and Table IV | The [original screening](../daily/primary/results.md) uses 16 features, five clients, 40-tree baselines, chronological windows of 209,182 / 37,241 / 84,029 days and three seeds. Its pooled and federated values refer to that protocol. The broader [ten-method benchmark](../daily/analysis/all-methods.csv) includes additional methods. Do not splice the new 2025 synthetic scores into those plots. |
| Stage 2, Table II and Table V | The [submitted results](../aee/comparison_org.csv) use seven LDAP silos, 62 features, a 14-day history, 230,979 / 33,284 / 66,189 days and disjoint users. Dates overlap. The 14 insider accounts are distinct from 197 malicious days. The [existing audit](../team/RECONCILIATION.md) flags full-window primary-PC construction and test-selected ROC maxima. Remove the categorical leakage-free claim. The local replay produced different checkpoints and AP values. Cite submitted numbers as contributor results. |
| Table V, equations 6–7 and p. 8 | F1 and balanced accuracy came from separate thresholds. Use the count-derived table below. Label .7391 and .8028 as average precision, as implemented in [the metric code](../../krish/flmaids/metrics.py). Trapezoidal PR-AUC and average precision are separately exported in this study. |
| Tables II and VI | Seven clients × 30 rounds gives 210 Bagging trees versus 56 Cyclic steps. The reported 20.2 / 16.0 seconds, 48.43 / 6.85 MB and 66.40 / 25.47 ms envelope timings have different budgets and measurement boundaries. They cannot establish an algorithm-wide speed ranking. The new equal-tree experiment reports both upload and download totals, with a separate deployment study. |
| Table III, Table VII and Figs. 4–5 | The [prototype](../../hybrid_krish/flmaids/hybrid_pqtls.py) exercises primitives with custom sessions. Its [transport CSV](../../hybrid_krish/results/table2_transport_protocols_comparison.csv) labels the costs as **56 Cyclic steps**. Its [summary](../../hybrid_krish/results/table1_fl_50_50_balanced_accuracy.csv) lists 201.62 + 27.21 ms for Bagging, which does not reconcile to Table VII's 149.12 ms. Preserve both historical sources without combining them. Do not reuse the claimed 96.67% and 99.57% savings as live TLS findings. |
| Hybrid details | The current OpenSSL channel authenticates with ML-DSA-65, without the manuscript's second ECDSA signature. The hybrid part is X25519 + ML-KEM-768. PSK requires completed handshakes and verified reuse. No 0-RTT updates. The adaptive arm changes employee encryption, never department transport based on positive-label rates. No claim of dual certificates, WAN testing, zeroization or formal security verification. |
| Equations 4–5 and Fig. 6 | The integrated policy uses α = 0.25 and scaled cutoffs 20/45/70. The raw validation F1 cutoff differs by run. Counts of alerts, tier assignments and blocked requests can differ. The 16 Cyclic false alerts versus 15 Tier-4 false denials need distinct denominators and thresholds. Historical 4 KiB timing savings use a different reference. The new demo holds step-up pending verification and keeps revoked accounts blocked. |
| Environment and conclusion | The manuscript cites an Intel/NVIDIA laptop. These runs use the local macOS CPU and loopback. Replace unresolved table and figure references on pp. 5 and 9. Sections IV–V call secure communication future work while VI–VII claim completion. Describe the prototype and the measured authenticated loopback implementation as separate stages. No demonstrated production or attack-resistance guarantee follows from prediction parity. |

### Same-cutoff correction for the manuscript

Recomputed solely from p. 8 counts. Balanced accuracy is half of recall plus specificity. Do not use these corrections to replace the separate validation-calibrated column.

| Submitted model | TP / FP / FN / TN | Recall | FPR | F1 | Alert BA | Separate validation BA | Retrospective ROC BA |
|---|---|---:|---:|---:|---:|---:|---:|
| Bagging | 121 / 43 / 76 / 65,949 | 61.42% | 0.0652% | .6704 | 80.68% | 96.41% | 97.96% |
| Cyclic | 115 / 16 / 82 / 65,976 | 58.38% | 0.0242% | .7012 | 79.18% | 97.35% | 97.83% |

## Original application study

The original chronological CERT benchmark yielded 98.72% balanced accuracy and 91.07% F1 for a frozen 900-tree FedXgbBagging blend across ten assignments. The 99.10% balanced accuracy result is a supplementary retrospective threshold analysis. The manuscript's user-disjoint CERT study and the independent departmental simulation address different populations.

In the five-department simulation, validation-selected models at 120 trees achieved mean F1 scores of 48.86% for Bagging and 38.06% for Cyclic. The separate validation-selected ensembles reached 50.44% and 48.04% at 240 and 480 trees, respectively. The application uses the Bagging ensemble. Its five-seed mean balanced accuracy was 77.43%. These synthetic results fall short of the target and do not independently validate the CERT scores. Across 21 matched transport runs, the application preserved model and prediction digests. Persistent hybrid TLS used the least wire overhead. Verified ticket resumption reduced the cost of unavoidable reconnects.

[Tables and figures](../../results/15_application/README.md) · [LaTeX](../../results/15_application/tables.tex) · [CERT threshold evidence](../blend/BALANCED.md)

## Branch and provenance audit

The audit started at review/two-layer-validation (93b0b1d). All fetched remote branch tips were ancestors. main and feature/flmaids-paper-optimization pointed to 37fe5a8, feature/flmaids-final-validation to 84d9945, feature/flmaids-security-integration to 9cec443, feature/flmaids-security-benchmark to f200ad9 and research-validation to 895ecea. The local review/pr-1 commit a0e3a65 was also present. See [contributor reconciliation](../team/RECONCILIATION.md) and [historical inventory](../../results/historical/INDEX.md). The new study neither retrains CERT nor replaces previous evidence.
