# FLMAIDS · Seven organizational clients with AEE

FedXgbBagging led federated mean F1 at 210 trees. FedXgbCyclic led at 56. The choice depends on training budget. Only bagging supports independent concurrent local updates followed by server aggregation in this comparison.

![210-tree comparison](detection-210.png)
![210-tree policy](policy-210.png)

[56-tree detection](detection-56.png) · [56-tree AEE](policy-56.png) · [Summary](summary.csv) · [Individual runs](runs.csv) · [Tier matrices](tiers.csv) · [Client profiles](silos.csv) · [Validation](validation.csv)

## Independent protocol

Use the 330,452 active CERT r4.2 days and 966 same-account positive days. Split 1,000 users into 700/100/200 train, validation and test users stratified by ever-positive status. Hold out test first. Seeds 17, 29 and 42 vary both user allocation and training. Seed 43 left the unknown silo empty and was replaced with 42 before fitting. Test positives are 203, 168 and 196 respectively, each across 14 insiders. This measures generalization across accounts with overlapping calendar dates. The previous five-client chronological benchmark is a separate task. The reference screenshots show 62 unspecified features and different split counts. No teammate code or scores entered these experiments.

Inputs consist of 16 training-standardized log daily features, 16 deviations from previous account means and 16 previous seven-active-day means of log counts. Use only earlier behavior for history, zero mean at cold start. No labels enter history. Use December 2009 LDAP functional units 1–6 plus unknown. The trusted local preparer makes disjoint client shards. Flower strategies share depth five, weight five and nominal rate 0.4. Bagging divides the rate by seven and appends seven concurrent local trees per round. Cyclic adds one per visit. Evaluate both at 56 and 210 trees (8 and 30 rotations). The screenshot compares 210 bagged trees with 56 cyclic trees. Centralized controls use the training union.

Lock the lowest validation F1-maximizing threshold per fit and budget before test replay. Report equal-weight means and sample SD. Test PR areas use trapezoidal integration. Curves average piecewise-linear paths over observed coordinates. ROC view ends at 0.25 FPR. Scenario 3 has only 2–4 positive days per split. An insider counts as detected if at least one positive day is flagged.

## AEE simulation

Model payloads in both directions use independent ephemeral in-process channel keys with tiers 1,1,2,3,1,3,1 by client. T1 uses AES-128-GCM, T2 AES-256-GCM and T3 nests AES-256-GCM inside ChaCha20-Poly1305. Messages bind the channel and step, with ordered counters. See [AEAD primitives](https://cryptography.io/en/latest/hazmat/primitives/aead/). wire_bytes counts ciphertext, nonces and tags, excluding network framing. crypto_ms sums local encryption and decryption operations. Training wall time includes communication processing and excludes validation.

One simulated 4 KiB request per test day uses the score relative to its locked cutoff. Below 10% of cutoff use T1, from 10% to below 50% use T2, from 50% to below cutoff use T3 with extra HMAC-SHA256. At or above cutoff revoke the local request grant and deny. These are independent experimental policy choices. T4 malicious share equals detection recall by construction. T3 does not establish that a threat was prevented. Static controls time identical admitted payloads, with fresh keys, encryption and decryption. Blocked requests are excluded from latency. The plots average static baselines across both models. No operational identity checks, remote revocation, durable key management, secure aggregation or post-quantum channel was tested. The model is a day-end detector, so these simulated decisions cannot demonstrate real-time protection.

From the repository root with pinned dependencies, the daily frame and original archive, use a fresh results/org_aee directory for a new training run.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
python -m src.aee.study "$HOME/Downloads/r4.2.tar.bz2"
python -m src.aee.evaluate
python -m src.aee.figures
python -m pytest -q tests/test_org_aee.py tests/test_bagging.py
```
