# Supervisor meeting brief

![Accuracy and elapsed training time](figures/supervisor.png)

Five seeds, 84,029 future active days, 244 malicious. Federated clients are department groups simulated on one Mac.

| Detector | Accuracy | Fit seconds | F1 |
|---|---:|---:|---:|
| Pooled XGBoost | 99.980% | 1.693 | .965 |
| Pooled MLP | 99.094% | .748 | .354 |
| FedAvg | 94.947% | .643 | .079 |
| FedProx | 94.715% | .902 | .070 |
| Cyclic | 99.914% | 2.477 | .865 |
| Bagging | 99.936% | 1.474 | .889 |

**Advance bagging for parallel training.** It retained 92.2% of pooled tree F1 and detected 215.6 of 244 malicious days on average. Cyclic detected 227.4 but averaged 31 extra false alarms. Across ten seeds bagging and cyclic had similar F1 (.867 and .862). Bagging finished earlier in all ten pairs.

**Avoid an accuracy-only headline.** Always benign scores 99.710%. Pooled trees lead accuracy under the same protocol. Five-worker bagging finished earlier than five-thread pooled trees (1.656 s) with one fifth the row exposures. Serial bagging needed 2.994 s. The published 95.55% MAIDS result uses a different dataset extension and task. There is no comparable published wall time.

**What federation buys.** Sites can train from assigned records and send model updates. This simulation still trusts a shared preparer. The main contribution is measuring the cost of locality across assignments, time, detection and policy errors.

**Hold automatic enforcement.** Eligibility added .48 µs per prepared bagging request but generated about 1,585 false denials. Local protected service averaged 52.27 µs versus 44.55 µs for scoring alone. Bagging TLS handshake and echo averaged 1.16 ms classical and 1.37 ms hybrid. Production needs real access logs, distributed isolation, independent testing and secure update governance.

[Report](REPORT.md) · [Team reconciliation](RECONCILIATION.md) · [Next validation needs](LIMITATIONS.md)
