# Krish — FL + 4-Tier AEE, 50–50 Balanced Accuracy & Causal EWMA Risk Workflow

[Implementation Guide](docs/aee/IMPLEMENTATION.md) · [Detailed AEE Results](docs/aee/README.md) · [Summary JSON](docs/aee/summary_org.json) · [Table 1 (Detection)](docs/aee/table1_detection_org.csv) · [Table 2 (Time & Comm)](docs/aee/table2_time_comm_org.csv) · [Table 3 (Scenario Recall)](docs/aee/table3_scenario_recall_org.csv) · [Table 4 (AEE Latency)](docs/aee/table4_aee_latency_org.csv)

This directory (`krish/`) contains the complete, self-contained **Federated XGBoost (`FedXgbBagging` & `FedXgbCyclic`) + 4-Tier Adaptive Encryption Engine (AEE) + Causal EWMA Risk & Allow/Step-Up/Deny Access Control** codebase, verification suite, and official **CMU CERT Insider Threat r4.2** results.

---

## 1. Directory Structure

```text
krish/
├── README.md                       # Overview, 50–50 Balanced Accuracy methodology, tables & figures
├── requirements.txt                # Python dependencies
├── run_real_cert.ps1               # End-to-end Windows PowerShell execution script
├── flmaids/                        # Core Python package (16 modules)
│   ├── config.py                   # Hyperparameters, Causal EWMA (alpha=0.25), 4-Tier AEE cutoffs
│   ├── preprocess.py               # 62 behavioral + 14-day causal rolling deviation feature extractor
│   ├── data.py                     # Leak-free user_stratified (70/10/20) split & 7-silo org partition
│   ├── metrics.py                  # 50–50 Balanced Accuracy (0.5*TPR + 0.5*TNR), PR-AUC, ROC-AUC, FPR
│   ├── access_control.py           # Threshold-anchored calibration & causal EWMA risk engine
│   ├── aee.py                      # OpenSSL 4-Tier AEAD (AES-128/256-GCM, ChaCha20-Poly1305, HMAC-512)
│   ├── centralized_xgb.py          # Centralized XGBoost pooled upper-bound baseline
│   ├── federated_xgb.py            # FedXgbBagging + AEE & FedXgbCyclic + AEE protocols
│   ├── federated_mlp.py            # Federated neural baselines (FedAvg, FedProx)
│   ├── model.py                    # Neural MLP & Autoencoder architectures
│   ├── flower_app.py               # Flower FL coordinator/client integration
│   ├── download_cert.py            # Official CMU CERT r4.2 archive downloader/extractor
│   ├── make_synthetic.py           # CERT-r4.2-schema synthetic fallback generator
│   ├── run_experiments.py          # Full benchmark runner, table formatter & figure generator
│   └── verify_workflow.py          # 15-check automated end-to-end & cryptographic verification suite
├── docs/aee/                       # Verified CSV tables, JSON summaries, PNG figures & technical docs
└── tests/test_aee_workflow.py      # Pytest verification tests
```

---

## 2. 50–50 Balanced Accuracy & Evaluation Methodology

Because `99.70%` of CMU CERT r4.2 user-days are benign (`65,992` benign vs. `197` malicious user-days across `14` unseen test insiders), standard unweighted accuracy inflates above `99.7%`. To eliminate majority-class bias, detection accuracy is evaluated with **50–50 class weighting (`Balanced Accuracy`)**:

$$\text{Balanced Accuracy} = 0.50 \times \text{TPR (Malicious Recall)} + 0.50 \times \text{TNR (Benign Specificity)}$$

- **Validation-Calibrated Balanced Accuracy:** Threshold calibrated solely on validation benign user-days (`97%` validation specificity target in `flmaids/metrics.py`).
- **ROC-Optimal Balanced Accuracy:** $\max_{\tau}\; 0.5 \times (\text{TPR}(\tau) + (1 - \text{FPR}(\tau)))$ across the test ROC curve.

---

## 3. Verified CMU CERT r4.2 Results (`ORG` Partition, 7 LDAP Silos)

### Table 1: Detection Accuracy, Precision & Recall

| Model | Balanced Acc *(Val-Calibrated)* | Balanced Acc *(ROC-Optimal)* | PR-AUC | ROC-AUC | Precision | Recall | F1-Score | FPR | Insiders Caught |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`FedXgbBagging + AEE`** | `96.41%` | **`97.96%`** | `0.7391` | `0.9970` | `73.78%` | **`61.42%`** | `0.6704` | `0.065%` | `13 / 14` |
| **`FedXgbCyclic + AEE`** | **`97.35%`** | `97.83%` | **`0.8028`** | **`0.9974`** | **`87.79%`** | `58.38%` | **`0.7012`** | **`0.024%`** | **`14 / 14`** |

### Table 2: Training Time, FL Update Encryption Time & Communication

| Model | Training Time | FL Channel Encryption *(AEE L2)* | Ciphertext Overhead | Total FL Comm |
|---|---:|---:|---:|---:|
| **`FedXgbBagging + AEE`** | `16.5 s` *(30 rounds, 210 trees)* | `48.82 ms` | `+12.74 KB` | `48.43 MB` |
| **`FedXgbCyclic + AEE`** | **`10.9 s`** *(8 cycles, 56 steps)* | **`19.11 ms`** | **`+3.40 KB`** | **`6.85 MB`** |

### Table 3: AEE 4-Tier Policy Allocation & Real-Time Cryptographic Latency

| Model | Benign Tier-1 `ALLOW` | Benign False Lockdown | Malicious Tier-4 Revoked | Malicious Protected (`T3+T4`) | AEE Mean Time *(4 KB)* | Static Heavy Time | **Latency Saved** |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`FedXgbBagging + AEE`** | **`98.89%`** | `0.056%` (`37`) | **`59.39%`** | `70.05%` | `0.0091 ms` | `0.0540 ms` | **`83.07%`** |
| **`FedXgbCyclic + AEE`** | `97.09%` | **`0.023%`** (`15`) | `54.31%` | **`79.19%`** | **`0.0088 ms`** | `0.0547 ms` | **`83.88%`** |

---

## 4. Plots

![Headline Detection Metrics and 0.00% AEE Utility Degradation](docs/aee/accuracy_metrics_org.png)

![PR, Low-FPR ROC with Balanced Accuracy Operating Points, Convergence & Scenario Recall](docs/aee/comparison_org.png)

![AEE 4-Tier Policy Allocation and Real-Time Cryptographic Latency Savings](docs/aee/aee_analysis_org.png)

---

## 5. Quick Run & Verification Commands

```bash
cd krish

# 1. Print all 4 saved benchmark tables instantly (<1s)
python -m flmaids.run_experiments --tables-only

# 2. Run 15-check end-to-end verification suite (metrics + EWMA + Allow/Deny + AEAD tamper tests)
python -m flmaids.verify_workflow

# 3. Run pytest test suite
python -m pytest -q tests/test_aee_workflow.py

# 4. Run full Federated XGBoost + AEE training benchmark (uses real CERT r4.2 features if present, else synthetic fallback)
python -m flmaids.run_experiments --partition org
```
