# Agent eligibility and enforcement

The earlier [adaptive encryption code](../../src/aee/channel.py) selected protection tiers and simulated access decisions. MAIDS uses AEE for Agent Eligibility Estimation. The new [policy](../../src/validation/eligibility.py) approximates its four checks. It has no real entitlement or prior verified leakage feed.

1. Treat a missing prior active day as unknown.
2. Treat current file use with no prior file activity as an unrecognized resource. Prior use is a weak proxy for permission.
3. Flag a history in which at least 5% of earlier active days contained both off-hours file and device activity.
4. Flag at least two such days among the previous seven active days.

These are illustrative thresholds, independent of outcome labels. The two incident checks reuse one behavioral proxy. Any flag or a model alert triggers simulated denial. State is derived before each day's current event enters history. Each day represents one hypothetical access. A prior day is not proof of entitlement and a positive day does not establish which request was malicious.

| Bagging stage | Accuracy | Recall | F1 | Malicious denied | Benign denied | Mean µs |
|---|---:|---:|---:|---:|---:|---:|
| Detector | 99.936% | .884 | .889 | 0 | 0 | 44.55 |
| Add eligibility alert | 98.095% | .934 | .222 | 0 | 0 | 46.31 |
| Enforce gate | 98.095% | .934 | .222 | 228 | 1,584.6 | 44.43 |
| Add protected release | 98.095% | .934 | .222 | 228 | 1,584.6 | 52.27 |

[Full scoring](eligibility.csv) covers all test days. The timed path executes one inference and decision per sampled request, withholds the payload on denial and encrypts then decrypts a synthetic 4 KiB record on allowed secured requests. A fresh random nonce is used per AES-256-GCM operation. Exact outcomes were checked against the vectorized policy. [Latency](latency.csv) uses 1,000 fixed random rows per seed per arm (5,000 timings per method per stage), including zero crypto time when denied. Features, history and keys are ready before timing. No remote service is included.

Secured bagging median 46.17 µs, p95 58.05 and p99 136.14. Within this path eligibility averaged .48 µs, decision .08, encryption including nonce 2.97 and decryption 1.36. Scheduling noise and instrumentation affect differences between stages. No speed benefit follows from the shorter observed gate-only mean. Adding 12.4 true alerts at the cost of about 1,560 extra false alarms is unsuitable for automatic blocking. Require real authorization evidence and prospective evaluation before live use.
