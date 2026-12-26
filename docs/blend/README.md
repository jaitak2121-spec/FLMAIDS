# Primary detector · matched hybrid security

**[Print the primary 900-tree results](./FLMAIDS_primary_results.pdf)**

The 900-tree FedXgbBagging blend is the accuracy-first FLMAIDS detector. It averaged **98.72% balanced accuracy, 86.01% precision, 97.50% recall and 91.07% F1** at the original validation-selected F2 cutoffs. Ordinary accuracy was 99.94%. The model missed 6.1 of 244 malicious days and falsely flagged 42.4 of 83,785 benign days per seed.

![Ten-seed detection, FL time, traffic and employee latency](comparison.png)

[Vector PDF](comparison.pdf) · [LaTeX table](table.tex) · [40 FL runs](transport.csv) · [20 employee replays](access.csv) · [Paired intervals](summary.csv) · [Original detection CSV](../security/target_test.csv)

## Matched comparison

| Arm | Department links | Employee keys | Complete FL time, mean ± SD | Traffic |
|---|---|---|---:|---:|
| A2 | Persistent | Fixed AES-256-GCM session keys | 13.69 ± 1.49 s | 139.83 MB |
| B1 | Persistent | Keys derived at tiers 2 and 3 | 13.44 ± 0.84 s | 139.83 MB |
| A3 | Verified PSK on each reconnect | Fixed AES-256-GCM session keys | 13.20 ± 0.76 s | 152.49 MB |
| B2 | Verified PSK on each reconnect | Keys derived at tiers 2 and 3 | 13.35 ± 0.88 s | 152.49 MB |

The department links use the same authenticated hybrid TLS in both approaches. The employee encryption comparison runs separately from the FL clock. B minus A averaged −0.24 s with a paired 95% interval of [−1.10, +0.61] for persistent links and +0.15 s [−0.35, +0.65] for reconnects. The experiment establishes no speed advantage for either approach. Persistent links used 12.67 MB less per fit. Across 40 fits, each of the 20 reconnect runs confirmed 870 resumptions, for **17,400 verified resumptions**. Early data was disabled.

The two employee policies produced the same tier and challenge decisions across 840,290 matched simulated requests. Each policy averaged 237.9 malicious denials, 42.4 false denials and 54.3 benign challenges. E5 averaged 4.75 µs per request and E6 averaged 4.84 µs. The mean paired difference was +0.09 µs [−0.0035, +0.185]. Use persistent hybrid TLS and resume when reconnecting. Use adaptive employee enforcement with the simpler fixed-key policy unless a separate requirement calls for tier-derived keys.

## Protocol and limits

We reused the original ten seeds (17, 29, 43, 59, 71, 83, 97, 107, 127 and 149), five department groups, chronological split and validation F2 gate with EWMA weight .75. Each run repeated all six training jobs in the original blend. The server used the ordered batched merge. Every delivered component reproduced its archived validation and test probabilities exactly. All four arms per seed matched ordered model payload hashes and byte counts. The fused scores reproduced the archived test error counts. No test-tuned model selection was performed.

The stopwatch sums the six full fit-and-delivery durations and excludes PKI generation, feature construction and employee replay. The simulation uses a shared Mac and loopback. The older three-seed measurements used another harness version. The same 2011 test cohort had already been examined. The current evidence supports the 900-tree model for detection and leaves the 90-tree model as a lower-cost reference. The 90-tree eight-arm comparison remains available. [Original model selection protocol](../security/TARGET.md) · [90-tree experiments](../paper/REPORT.md)

With the authorized CERT feature cache and archived blend checkpoints, run from the repository root in the [study environment](../paper/METHODS.md).

~~~bash
bash scripts/build_security.sh
python -m src.paper.blend transport
python -m src.paper.blend access
python -m scripts.blend_report
~~~

The last command works with public aggregates alone. Use a separate checkout to repeat the benchmark because the driver reuses completed entries under ignored `results/blend/`.
