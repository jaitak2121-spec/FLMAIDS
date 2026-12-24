# Published MAIDS and the matched adaptation

Gupta, Saxena, Gupta and Singh, [MAIDS](https://doi.org/10.1007/s10586-023-04263-9), Cluster Computing 27, 6167–6184 (2024). The supplied article describes agent eligibility followed by XGBoost-based XC-MAP classification before access. Section 4 evaluates previous unauthorized distributions relative to accesses, frequency of unauthorized attempts, known history and authorized data membership. Equations 9–10 flag any adverse factor. Section 5 describes one-hot encoding, min–max scaling and greedy tree optimization. The paper discusses periodic retraining.

Section 7.3 uses extended CERT r4.2 with 10,000 agents and three categories including unknown. Live profession, request count, type and limit are combined with leakage, request and retention history. Table 4 reports 95.55% accuracy, 95.30% precision, 95.50% recall and 95.20% F1. Table 5 lists 95.30% recall. The supplied paper reports two Xeon Silver 4114 processors, 40 reported cores, 2.20 GHz, 128 GB, Ubuntu 16.04 LTS and Python 3.9. Its O(tmxyN) estimate gives no matching wall-clock measurement. Data and code are listed as available on request. The extended records, exact feature mapping, entitlement logs, splits, cutoffs and complete implementation were unavailable.

Our centralized adaptation uses the same 48 behavioral features, labels, day-end observations, training-only scaling, chronological windows, validation F1 procedure and histogram tree budget as both federated models. It substitutes observed activity for access records. The [eligibility layer](AEE.md) combines four proxy flags with predictions downstream. This changes the order of operations. Training a classifier to recover labels fabricated by its own policy would be circular. Unknown is a gate condition here, outside the binary classifier.

| Matched comparison | Accuracy | F1 | Fit s | Secured proxy accuracy | Secured proxy F1 | Local service mean µs |
|---|---:|---:|---:|---:|---:|---:|
| Central adaptation | 99.980% | .965 | 1.693 | 98.108% | .229 | 48.26 |
| FLMAIDS bagging | 99.936% | .889 | 1.474 | 98.095% | .222 | 52.27 |
| FLMAIDS cyclic | 99.914% | .865 | 2.477 | 98.062% | .220 | 48.11 |

Pooled detection retained the highest accuracy. Bagging retained about 92.2% of its mean F1. The comparison provides no direct evidence of improvement over the published model. Live access decisions require request-time features, authoritative permissions and externally observed outcomes.
