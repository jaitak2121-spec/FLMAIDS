# FLMAIDS Technical Implementation & Verification Guide

This document details the finalized implementation of the **Federated Learning + Causal EWMA Risk Engine + Adaptive Encryption Engine (AEE)** pipeline, verified metric definitions, organized output artifacts, and integration hooks prepared for the upcoming **Security Layer** phase.

---

## 1. Data & Feature Pipeline (`preprocess.py`, `data.py`, `config.py`)

* **Dataset**: Official CMU CERT Insider Threat `r4.2` (`1,000` employees, `70` insiders across Scenarios 1–3, `330,452` user-days).
* **62 Behavioral & Deviation Features**:
  * Daily activity counts, after-hours ratios, session start/end hours, unique PCs, non-own-PC logons, USB connect/disconnect intensities, document/archive/executable/keylogger file operations, internal/external/BCC email traffic, domain-matched HTTP categories (`http_job`, `http_competitor`, `http_cloud`, `http_leak`, `http_hack`), OCEAN psychometric attributes, and `is_it_admin`.
  * **14-Day Causal Rolling Deviations (`dev_*`)**: Per-user z-score / deviation against each employee's strictly past 14-day behavioral baseline (`ROLLING_WINDOW = 14`).
* **Leak-Free Splitting (`SPLIT_MODE = "user_stratified"`)**:
  * Employees are partitioned into **disjoint user sets** (`70%` train = `230,979` days, `10%` validation = `33,284` days, `20%` test = `66,189` days) stratified by insider scenario. Zero historical days of any test user ever appear in training or validation.
* **Cross-Silo Federated Partitioning (`partition = "org"`)**:
  * Partitions training users across the `7` real LDAP organizational units (`Administration`, `ResearchAndEngineering`, `Manufacturing`, `Finance`, `SalesAndMarketing`, `PurchasingAndContracts`, `unknown`), preserving natural quantity skew (`346` to `75,045` rows/silo) and label skew (`0.000%` to `0.711%` insider rate, including a zero-insider silo).

---

## 2. Federated XGBoost & AEE Layer-2 Channel Security (`federated_xgb.py`, `flower_app.py`)

Two tree-based federated strategies are implemented (both standalone and via `flwr.server.Server` in `flower_app.py`):

1. **`FedXgbBagging + AEE`**:
   * Each Data Owner boosts `1` histogram tree per round (`30` rounds $\times$ `7` silos = `210` trees) on top of the global ensemble (`base_score = 0.5`, ensuring compatibility even on 0-positive silos).
   * Tree JSON payloads are aggregated via `flwr.server.strategy.fedxgb_bagging.aggregate`.
2. **`FedXgbCyclic + AEE`**:
   * Sequential ring boosting across all `7` Data Owners for `8` cycles (`56` sequential steps), achieving `6.85 MB` total communication (`7.1×` lower than Bagging).
3. **AEE Layer-2 FL Update Protection**:
   * Each Data Owner's serialized tree JSON update is encrypted before transmission using an AEAD tier selected from the silo's positive threat rate (`select_silo_update_tier`: `<0.3%` $\rightarrow$ Tier 1 `AES-128-GCM`; `0.3%–0.6%` $\rightarrow$ Tier 2 `AES-256-GCM`; `>=0.6%` $\rightarrow$ Tier 3 Dual `AES-256-GCM + ChaCha20-Poly1305 + HMAC-SHA512`) with round- and silo-bound AAD (`"bagging|r=<rnd>|k=<cid>"`).
   * Because AEAD decryption at the Coordinator is bit-for-bit lossless (`assert dec_bytes == tree_bytes`), FL channel security incurs **`0.00%` detection degradation**.

---

## 3. Detection-to-Allow/Deny Workflow (`access_control.py`, `aee.py`)

Every user data-access request flows through four deterministic stages implemented in `AdaptiveEncryptionEngine.process_access_request()` and batch-evaluated in `evaluate_aee_integration()`:

1. **Threshold-Anchored Probability Calibration (`calibrate_prob`)**:
   * Maps raw tree probability $p_{u,t} \in [0, 1]$ piecewise-linearly relative to the validation F1-optimal threshold $\tau_{\text{raw}}$ so that $p_{u,t} = \tau_{\text{raw}}$ maps exactly to $\tilde{p}_{u,t} = 0.70$ (the `DENY_LOCKDOWN` boundary).
2. **Causal EWMA Temporal Risk Scoring (`risk_scores`, $\alpha = 0.25$)**:
   * Computes per-user causal risk $E_{u,t} = 0.25 \cdot (100\tilde{p}_{u,t}) + 0.75 \cdot E_{u,t-1}$ and $R_{u,t} = \max(E_{u,t}, 100\tilde{p}_{u,t}) \in [0, 100]$, capturing multi-day exfiltration persistence while never damping an acute single-day spike.
3. **Unified Access Control Gate & 4-Tier Cryptographic Policy**:

| Risk Score $R_{u,t}$ | High-Level `access_decision` | AEE Tier & `policy_decision` | Cryptographic Enforcement (`aee.py`) |
|---|---|---|---|
| $R < 20.0$ | **`ALLOW`** | **Tier 1 (`ALLOW`)** | `AES-128-GCM` using HKDF-derived cached session DEK (fast path) |
| $20.0 \le R < 45.0$ | **`ALLOW`** | **Tier 2 (`ALLOW_MONITORED`)** | `AES-256-GCM` with fresh 16B random salt + ephemeral per-request HKDF-SHA256 DEK |
| $45.0 \le R < 70.0$ | **`STEP_UP`** | **Tier 3 (`STEP_UP_MFA`)** | Session DEK rotation + Dual-layer `AES-256-GCM` $\rightarrow$ `ChaCha20-Poly1305` + 64B `HMAC-SHA512` seal |
| $R \ge 70.0$ *(or revoked)* | **`DENY`** | **Tier 4 (`DENY_LOCKDOWN`)** | Active DEK zeroization/revocation + stateful `revoked_users` lock + 64B `HMAC-SHA512` signed SOC alert |

4. **Stateful Lockdown & SOC Reinstatement**:
   * Once an entity enters Tier 4, `entity_id` is recorded in `revoked_users`: any attempt to decrypt previously cached ciphertexts raises `PermissionError`, and any subsequent access request is immediately denied regardless of its raw probability until `reinstate_user(entity_id)` is called after SOC clearance.

---

## 4. Metric Definitions (`metrics.py`)

Because `99.70%` of CMU CERT r4.2 test user-days are benign (`65,992` benign vs. `197` malicious), unweighted accuracy (`~99.85%`) is dominated by True Negatives. FLMAIDS therefore evaluates and exports:
* **`balanced_accuracy` (`Val-Calibrated`)**: $\frac{1}{2}(\text{TPR} + \text{TNR})$ evaluated on unseen test users using the threshold calibrated at `97%` validation benign specificity (`best_balanced_threshold`).
* **`roc_balanced_accuracy` (`ROC-Optimal`)**: $\max_\tau \frac{1}{2}(\text{TPR}(\tau) + \text{TNR}(\tau))$ along the test ROC curve.
* **`pr_auc` & `roc_auc`**: Average Precision and Area Under ROC Curve over normalized causal risk scores $R_{u,t} / 100$.
* **`precision`, `recall`, `f1`, `fpr`, `insiders_detected`, `recall_by_scenario`**: Evaluated at the validation F1-optimal high-precision SOC alert threshold (`best_threshold`).

---

## 5. Organized Result Artifacts (`results_real_r42/`)

* **Formatted Summary Tables (Paper / Terminal Ready)**:
  * `table1_detection_org.csv` — Balanced Accuracy, PR-AUC, ROC-AUC, Precision, Recall, F1, FPR, Insiders Caught
  * `table2_time_comm_org.csv` — Training Time, AEE Layer-2 FL Crypto Time, Ciphertext Overhead, Total Comm MB
  * `table3_scenario_recall_org.csv` — Scenario 1, Scenario 2, and Scenario 3 Recall Breakdown
  * `table4_aee_latency_org.csv` — 4-Tier Allocation Shares & Per-4KB Cryptographic Latency Savings
* **Machine-Readable Metrics & Full Decision Logs**:
  * `summary_org.json`, `comparison_org.csv`, `aee_comparison_org.csv`, `scenario_recall_org.csv`, `silo_profile_org.csv`
  * `aee_decisions_bagging_org.csv` & `aee_decisions_cyclic_org.csv` — Full `66,189`-row audit logs (`user`, `day`, `label`, `p`, `risk`, `access_decision`, `aee_tier`, `policy_decision`, `aee_cipher`)
  * `baselines_neural/` — Archived `FL-MLP (FedProx)` real CERT r4.2 baseline metrics and scores
* **Publication Figures**:
  * `comparison_org.png` — 4-panel PR Curve, ROC Curve + Balanced Accuracy markers, Federated Convergence, and Scenario Recall
  * `accuracy_metrics_org.png` — 2-panel Headline Accuracy/Metrics & With-vs-Without-AEE (`0.00%` degradation) chart
  * `aee_analysis_org.png` — 2-panel AEE 4-Tier Policy Allocation & Cryptographic Latency Comparison

---

## 6. Readiness for Security Layer Implementation

The following clean extension interfaces in `flmaids` are verified and ready for the next-phase **Security Layer** integration:
* `AdaptiveEncryptionEngine.process_access_request(entity_id, raw_prob, thr, plaintext, aad)` — Stateless/stateful per-request gateway hook returning `(envelope_bytes, decision_metadata)`.
* `AdaptiveEncryptionEngine.decrypt_payload(envelope, entity_id, aad)` — Enforces revocation checks, AAD context binding, GCM/Poly1305 tag verification, and Tier-3 `HMAC-SHA512` integrity verification.
* `AdaptiveEncryptionEngine.revoke_key(entity_id)` & `reinstate_user(entity_id)` — Session key lifecycle and SOC lockdown/recovery hooks.
