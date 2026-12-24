# Hybrid Krish — Zero-Risk-Check `Hybrid PQ-TLS 1.3 + 0-RTT PSK` Transport Security & 50–50 Balanced Accuracy Benchmark

[Summary JSON](results/hybrid_pqtls_summary.json) · [Table 1 (50–50 Balanced Accuracy & FL)](results/table1_fl_50_50_balanced_accuracy.csv) · [Table 2 (4-Protocol Transport Comparison)](results/table2_transport_protocols_comparison.csv) · [Table 3 (Handshake Byte Breakdown)](results/table3_handshake_byte_breakdown.csv)

This directory (`hybrid_krish/`) implements and benchmarks the **Post-Quantum Transport Security Layer (`Hybrid PQ-TLS 1.3 + 0-RTT PSK`)** for **FLMAIDS** on the official **CMU CERT Insider Threat r4.2** dataset (`62` behavioral features, `7` departmental Data Owners, `66,189` unseen-employee test user-days) evaluated with **50–50 Balanced Accuracy (`0.5 * TPR + 0.5 * TNR`)**.

---

## 1. Threat Model & Why Zero Risk-Check Is Needed in Transport Security

- **Trusted Purchased Cloud & Trusted Endpoints:** Both the **Cloud Server (`FL Coordinator + MAIDS Detection + Data Repository`)** and authenticated **Data Owners / Data Users** operate within organizational trust boundaries.
- **Untrusted External Network Links:** Communication channels (`Data Owners <-> Cloud` and `Cloud <-> Data Users`) traverse untrusted networks exposed to passive eavesdropping, *Harvest-Now, Decrypt-Later (HNDL)* quantum adversaries, and active spoofing/tampering.
- **Clean Zero-Risk-Check Design:** Because both Cloud and Data Users are trusted, **no per-request risk-score switching is required in the transport encryption layer**. Instead:
  1. **Initial `1-RTT` Hybrid PQ-mTLS Mutual Handshake:** Each trusted Data Owner (`7` silos) and Data User authenticates once via dual **`ECDSA-P256 + ML-DSA-65` (FIPS 204)** signatures and establishes a double-locked classical + post-quantum master secret via **`X25519 + ML-KEM-768` (FIPS 203)** (`HKDF-SHA384`).
  2. **`0-RTT PSK` Resumed `AES-256-GCM` Transport:** Subsequent FL rounds (`30` Bagging rounds / `56` Cyclic steps) and Data User transfers resume via cached **`0-RTT PSK`** tickets with per-record `HKDF-SHA384` derived **`AES-256-GCM`** authenticated encryption—eliminating repeated `~20.5 ms` PQC handshakes while maintaining full `256-bit` AEAD confidentiality and integrity on `100%` of traffic.

---

## 2. Directory Structure

```text
hybrid_krish/
├── README.md                                       # Threat model, tables, figures & run commands
├── requirements.txt                                # Python dependencies (incl. pqcrypto & cryptography)
├── flmaids/
│   ├── hybrid_pqtls.py                             # Real OpenSSL 3.5 + FIPS 203/204 transport protocols
│   ├── run_hybrid_benchmark.py                     # End-to-end FL + 4-protocol PQC benchmark & plotter
│   ├── config.py, data.py, preprocess.py, ...      # Core 50–50 Balanced Accuracy FLMAIDS pipeline
├── results/
│   ├── table1_fl_50_50_balanced_accuracy.csv       # FedXgbBagging & FedXgbCyclic over Hybrid PQ-TLS+PSK
│   ├── table2_transport_protocols_comparison.csv   # Classical vs Static PQC vs Hybrid PQ-TLS (+/- PSK)
│   ├── table3_handshake_byte_breakdown.csv         # Exact wire byte breakdown (9,156 B initial, 29 B record)
│   ├── hybrid_pqtls_summary.json                   # Complete machine-readable benchmark metrics
│   ├── hybrid_pqtls_transport_comparison.png       # 3-panel accuracy, FL security time & transfer latency plot
│   └── hybrid_pqtls_fl_detection_curves.png        # 4-panel PR, Low-FPR ROC, Convergence & Scenario Recall
└── tests/
    └── test_hybrid_pqtls.py                        # Automated cryptographic & artifact verification suite
```

---

## 3. Experimental Results on Official CMU CERT r4.2 (`ORG` Partition)

### Table 1: 50–50 Balanced Accuracy (`0.5 * TPR + 0.5 * TNR`) & FL Over `Hybrid PQ-TLS 1.3 + 0-RTT PSK`

| Model | 50–50 Bal-Acc *(Val)* | 50–50 Bal-Acc *(ROC)* | PR-AUC | ROC-AUC | Precision | Recall | F1-Score | FPR | Insiders Caught | `1-RTT` PQ Handshakes | `0-RTT PSK` Resumptions | PQ Wire Overhead | Total FL Comm | Utility Loss |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`FedXgbBagging + Hybrid PQ-TLS 1.3 + PSK`** | `96.41%` | **`97.96%`** | `0.7391` | `0.9970` | `73.78%` | **`61.42%`** | `0.6704` | `0.065%` | `13 / 14` | `7` (`201.62 ms`) | `203` (`27.21 ms`) | `+68.54 KB` | `48.49 MB` | **`0.00%`** |
| **`FedXgbCyclic + Hybrid PQ-TLS 1.3 + PSK`** | **`97.35%`** | `97.83%` | **`0.8028`** | **`0.9974`** | **`87.79%`** | `58.38%` | **`0.7012`** | **`0.024%`** | **`14 / 14`** | `7` (`220.48 ms`) | `49` (`10.82 ms`) | **`+64.17 KB`** | **`6.91 MB`** | **`0.00%`** |

### Table 2: Zero-Risk-Check Transport Security Protocol Comparison

| Transport Protocol *(Zero Risk Check)* | Algorithms | Quantum-Safe | Classical Backup | `1-RTT` Handshake | Resumed `4 KB` Transfer | Avg Data User Request *(66,189)* | Latency Saved vs. No-PSK | `FedXgbCyclic` *(56 Steps)* Sec Time | `FedXgbCyclic` *(56 Steps)* Overhead |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Classical TLS 1.3 mTLS + PSK** | `X25519 + ECDSA-P256 + 0-RTT PSK + AES-256-GCM` | ❌ No | ✅ Yes | `0.47 ms` (`0.26 KB`) | `0.0283 ms` | `0.0297 ms` | `99.86%` | `4.89 ms` | `+3.40 KB` |
| **Static Lattice PQC (No PSK)** | `ML-KEM-768 + ML-DSA-65 + AES-256-GCM` | ✅ Yes | ❌ No | `20.53 ms` (`8.68 KB`) | `20.5613 ms` | `20.5613 ms` | `3.70%` | `1,151.43 ms` | `+487.76 KB` |
| **Hybrid PQ-TLS 1.3 (No PSK)** | `X25519+ML-KEM-768 + ECDSA+ML-DSA-65 + AES-256-GCM` | ✅ Yes | ✅ Yes | `21.32 ms` (`8.88 KB`) | `21.3511 ms` | `21.3511 ms` | `0.00%` | `1,195.66 ms` | `+499.02 KB` |
| **`Hybrid PQ-TLS 1.3 + 0-RTT PSK` *(Proposed)*** | `X25519+ML-KEM-768 + ECDSA+ML-DSA-65 + 0-RTT PSK + AES-256-GCM` | ✅ **Yes** | ✅ **Yes** | `20.46 ms` (`8.94 KB`) | **`0.0283 ms`** | **`0.0901 ms`** | **`99.58%`** | **`144.77 ms`** *(**`87.9%` faster**)* | **`+64.18 KB`** *(**`7.8x` smaller**)* |

### Table 3: `Hybrid PQ-TLS 1.3 + 0-RTT PSK` Exact Wire Byte Breakdown

| Handshake / Record Component | Cryptographic Standard | Wire Size (Bytes) |
| :--- | :--- | :---: |
| `X25519` Ephemeral Key Shares *(Client + Server)* | RFC 7748 (`ECDHE`) | `64 B` |
| `ML-KEM-768` Public Key Share *(Server)* | NIST FIPS 203 | `1,184 B` |
| `ML-KEM-768` Ciphertext Share *(Client)* | NIST FIPS 203 | `1,088 B` |
| `ECDSA-P256` Mutual Signatures *(Client + Server)* | FIPS 186-5 | `~142 B` |
| `ML-DSA-65` Mutual Signatures *(Client + Server)* | NIST FIPS 204 | `6,618 B` |
| Encrypted `0-RTT PSK` Session Ticket (`AES-256-GCM`) | RFC 8446 (`TLS 1.3`) | `60 B` |
| **Total `1-RTT` Initial Mutual Handshake Payload** | **Hybrid PQ-TLS 1.3** | **`9,156 B` (`8.94 KB`)** |
| **`0-RTT PSK` Resumed Record Overhead** *(1B Header + 12B Nonce + 16B GCM Tag)* | **`AES-256-GCM` AEAD** | **`29 B`** |

---

## 4. Figures

### 50–50 Balanced Accuracy, FL Channel Security Cost & Data-Transfer Latency Comparison
![Hybrid PQ-TLS 1.3 + 0-RTT PSK Transport Comparison](results/hybrid_pqtls_transport_comparison.png)

### PR, Low-FPR ROC (50–50 Balanced Accuracy Operating Point), Convergence & Per-Scenario Recall
![Federated Detection Curves Over Hybrid PQ-TLS 1.3 + PSK](results/hybrid_pqtls_fl_detection_curves.png)

---

## 5. Reproduce & Verify

```bash
cd hybrid_krish

# 1. Run cryptographic & result verification suite
python tests/test_hybrid_pqtls.py

# 2. Re-run full Federated XGBoost + Hybrid PQ-TLS 1.3 + PSK benchmark
python -m flmaids.run_hybrid_benchmark --out results
```
