# FL + Adaptive Encryption Engine (AEE) & Allow/Step-Up/Deny Workflow

[Implementation Guide](IMPLEMENTATION.md) · [Summary JSON](summary_org.json) · [Detection CSV](table1_detection_org.csv) · [Time & Comm CSV](table2_time_comm_org.csv) · [Scenario Recall CSV](table3_scenario_recall_org.csv) · [AEE Latency CSV](table4_aee_latency_org.csv)

This module completes the **MAIDS Detection + Adaptive Encryption Engine (AEE)** integration and **Allow / Step-Up / Deny Access Control** workflow on the official CMU CERT Insider Threat `r4.2` dataset (`62` behavioral + 14-day causal rolling deviation features across `7` real LDAP organizational silos under a strict `user_stratified` unseen-employee split).

---

## 1. End-to-End Detection-to-Allow/Deny Architecture

1. **Federated XGBoost (`FedXgbBagging` & `FedXgbCyclic`) + AEE Layer-2 Channel Protection**:
   * Each Data Owner boosts histogram trees locally (`raw` logs never leave the silo) and seals serialized tree JSON updates inside authenticated OpenSSL AEAD envelopes (`Tier 1 AES-128-GCM`, `Tier 2 AES-256-GCM`, or `Tier 3 AES-256-GCM + ChaCha20-Poly1305 + HMAC-SHA512` selected adaptively from silo threat level).
   * Because AEAD verification and decryption at the Coordinator are bit-for-bit lossless, FL channel protection incurs **`0.00%` detection utility loss**.
2. **Causal EWMA Temporal Risk Engine (`ewma_alpha = 0.25`)**:
   * Calibrates daily insider probabilities relative to the validation F1 threshold and applies strictly causal per-user EWMA smoothing ($R_{u,t} \in [0, 100]$) to retain elevated risk across multi-day exfiltration campaigns without damping acute spikes.
3. **Unified Access Control Gate & AEE Layer-1 Data Protection**:
   * **`R < 20` (`ALLOW` / Tier 1 `ALLOW`)**: Fast cached `AES-128-GCM` session DEK (`97.09%–98.89%` of benign traffic).
   * **`20 <= R < 45` (`ALLOW` / Tier 2 `ALLOW_MONITORED`)**: Fresh 16B random salt + ephemeral per-request `HKDF-SHA256` `AES-256-GCM` DEK.
   * **`45 <= R < 70` (`STEP_UP` / Tier 3 `STEP_UP_MFA`)**: Session key rotation + cascaded `AES-256-GCM` $\rightarrow$ `ChaCha20-Poly1305` + 64B `HMAC-SHA512` integrity seal.
   * **`R >= 70` (`DENY` / Tier 4 `DENY_LOCKDOWN`)**: Immediate DEK zeroization/revocation, stateful `revoked_users` lock, and 64B `HMAC-SHA512` signed SOC lockdown token.

---

## 2. Verified Benchmark Results (`ORG` Partition, Unseen-User Split)

Evaluated on `66,189` held-out user-days (`197` malicious days across `14` unseen insiders; `65,992` benign days).

### Table 1: Detection Accuracy, Precision & Recall

| FLMAIDS Model | Balanced Acc *(Val-Calibrated)* | Balanced Acc *(ROC-Optimal)* | PR-AUC | ROC-AUC | Precision | Recall | F1-Score | FPR | Insiders Caught |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`FedXgbBagging + AEE`** | `96.41%` | **`97.96%`** | `73.91%` | `99.70%` | `73.78%` | **`61.42%`** | `67.04%` | `0.065%` | `13 / 14` |
| **`FedXgbCyclic + AEE`** | **`97.35%`** | `97.83%` | **`80.28%`** | **`99.74%`** | **`87.79%`** | `58.38%` | **`70.12%`** | **`0.024%`** | **`14 / 14`** |

### Table 2: Training Time, FL Update Encryption Time & Communication

| FLMAIDS Model | Total Training Time | FL Channel Encryption Time *(AEE Layer 2)* | AEE Ciphertext Overhead | Total FL Communication |
|---|---:|---:|---:|---:|
| **`FedXgbBagging + AEE`** | `16.5 s` *(30 rounds, 210 trees)* | `48.82 ms` | `+12.74 KB` | `48.43 MB` |
| **`FedXgbCyclic + AEE`** | **`10.9 s`** *(8 cycles, 56 steps)* | **`19.11 ms`** | **`+3.40 KB`** | **`6.85 MB`** |

### Table 3: Per-Scenario Insider Recall Breakdown

| FLMAIDS Model | Scenario 1 *(Exfiltration)* | Scenario 2 *(Job Theft)* | Scenario 3 *(IT Admin)* | Overall PR-AUC | Overall F1 |
|---|---:|---:|---:|---:|---:|
| **`FedXgbBagging + AEE`** | `81.2%` | **`59.9%`** | `50.0%` | `73.91%` | `67.04%` |
| **`FedXgbCyclic + AEE`** | **`93.8%`** | `55.4%` | `50.0%` | **`80.28%`** | **`70.12%`** |

### Table 4: AEE 4-Tier Protection & Real-Time Data-Access Encryption Latency

| FLMAIDS Model | Benign Tier-1 `ALLOW` | Benign False Lockdown | Malicious Tier-4 Revoked | Malicious Hardened (`T3 + T4`) | AEE Mean Time *(per 4 KB)* | Static Heavy Time *(Always Tier 3)* | **Crypto Time Saved** |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`FedXgbBagging + AEE`** | **`98.89%`** | `0.056%` (`37`) | **`59.39%`** | `70.05%` | **`0.0091 ms`** | `0.0540 ms` | **`83.07%`** |
| **`FedXgbCyclic + AEE`** | `97.09%` | **`0.023%`** (`15`) | `54.31%` | **`79.19%`** | **`0.0088 ms`** | `0.0547 ms` | **`83.88%`** |

---

## 3. Evaluation Figures

### Detection Performance & With-vs-Without-AEE Utility Preservation
![Headline Balanced Accuracy and AEE Utility Preservation](accuracy_metrics_org.png)

### PR, ROC + Balanced Accuracy Operating Points, Convergence & Scenario Recall
![Federated XGBoost + AEE Detection Curves](comparison_org.png)

### AEE 4-Tier Policy Allocation & Cryptographic Latency Savings
![AEE Policy Allocation and Cryptographic Overhead](aee_analysis_org.png)

---

## 4. Reproduce & Verify

```bash
# 1. Extract 62-feature user-day + 14-day rolling deviation table from raw CERT r4.2
python -m flmaids.preprocess --raw data/r4.2 --answers data/answers --out data/features_r42_real.csv.gz

# 2. Run full Federated XGBoost + AEE benchmark & regenerate tables/plots
python -m flmaids.run_experiments --partition org

# 3. Print formatted summary tables instantly (<1s)
python -m flmaids.run_experiments --tables-only

# 4. Run end-to-end verification suite & pytest checks
python -m flmaids.verify_workflow
python -m pytest -q tests/test_aee_workflow.py
```
