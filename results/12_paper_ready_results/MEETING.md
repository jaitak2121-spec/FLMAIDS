# Professor meeting · three-minute guide

[Dashboard](../README.md) · [Paper overview](FINAL_RESULTS.md) · [All plots](README.md)

### 0:00–0:35 | Why ordinary accuracy misleads

“Our study flags a malicious account-day after daily activity is available. There were 244 malicious days among 84,029 test days. Labeling every day benign would give us 99.71% ordinary accuracy while finding no malicious days. That is why we report balanced accuracy, precision and F1 at the same validation-selected cutoff.”

### 0:35–1:15 | Show the trade-off

![Detection and fit](../02_centralized_and_federated_models/time_quality.png)

“Cyclic needed 120 sequential steps. Five clients in Bagging built the same number of trees in 24 rounds. Bagging trained faster on every assignment. We then reduced the budget to 90 trees and batched the aggregation. Fit time fell to 0.72 seconds. Balanced accuracy was 94.61% against 94.81% for the reference. We selected the efficient version because we expect frequent updates.”

### 1:15–2:00 | Explain what the TLS clock includes

“We ran the frozen model 80 times. The server recovered the same model under all conditions. Keeping the authenticated connection open used 10.19 MB. Ticket resumption saved about 85% of handshake time on reconnect. Complete training improved about 5% versus opening a full session each round. Trusted departments can keep one strong security policy throughout.”

### 2:00–2:40 | Explain employee risk

“Employee behavior drives monitoring, extra authentication and denial locally. Both key policies denied about 218 malicious days, misclassified 41 benign days and challenged 48 benign requests. The risk gate determined these actions. Deriving additional keys did not change a single action. We prefer the simpler key policy unless stronger compartmentalization is required.”

### 2:40–3:00 | State the next research question

“Central XGBoost performed best with pooled records. We chose federated training to preserve departmental locality. The original MAIDS paper uses a different agent-level task. We still need independent days and a realistic network to check our operating point and latency.”

If asked about 99% balanced accuracy, show the [separate blend and gate settings](../04_model_optimization/README.md). If asked about timing confidence, open the [paired estimates](../10_statistical_analysis/README.md).
