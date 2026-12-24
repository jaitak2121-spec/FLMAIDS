# Protecting FedXgbBagging updates

[Speaking guide](SPEAKING.md) · [PR review](REVIEW.md) · [Threat model](THREATS.md) · [Runbook](REPRODUCE.md) · [All figures](FIGURES.md)

## Decision

Use **H1** as the research default when hybrid exchange and post-quantum peer authentication are both required. Use **S6** if the deployment must retain ECDSA certificates and can accept classical authentication. **S4** had the lowest observed persistent mean among profiles using ML-KEM and ML-DSA. It is a useful simpler comparator. S2 had the lowest classical persistent mean. These rankings describe the sample. Their uncertainty does not establish a fastest implementation across machines.

All 272 transport comparisons matched the saved predictions exactly. Ten paired seeds by ten configurations by two connection policies give 200 five-client fits. Another 72 measure scaling. The main held-out task consists of 84,029 future account-days, 244 positive. One test period is reused across seeds. [Prior leakage audit](../validation/AUDIT.md).

## A. Two-process training

| Profile | Exchange | Certificate signature | Record protection | Persistent s ± SD | Median s | Fresh s | Persistent MB | Fresh MB |
|---|---|---|---|---:|---:|---:|---:|---:|
| S0 | Plain loopback | — | — | 1.594 ± .167 | 1.539 | 1.642 | 16.332 | 16.332 |
| S1 | X25519 | ECDSA P-256 | AES-128-GCM | 1.865 ± .686 | 1.636 | 1.711 | 16.370 | 16.638 |
| S2 | X25519 | ECDSA P-256 | AES-256-GCM | 1.551 ± .178 | 1.482 | 1.580 | 16.370 | 16.642 |
| S3 | X25519 | ECDSA P-256 | ChaCha20-Poly1305 | 1.610 ± .280 | 1.517 | 1.579 | 16.370 | 16.638 |
| S4 | ML-KEM-768 | ML-DSA-65 | AES-256-GCM | 1.579 ± .175 | 1.509 | 1.622 | 16.516 | 20.143 |
| S5 | ML-KEM-1024 | ML-DSA-87 | AES-256-GCM | 1.615 ± .206 | 1.521 | 1.665 | 16.572 | 21.503 |
| S6 | X25519 + ML-KEM-768 | ECDSA P-256 | AES-256-GCM | 1.585 ± .171 | 1.601 | 1.601 | 16.381 | 16.914 |
| H1 | X25519 + ML-KEM-768 | ML-DSA-65 | AES-256-GCM | 1.619 ± .154 | 1.619 | 1.656 | 16.516 | 20.151 |
| H2 | P-384 + ML-KEM-1024 | ML-DSA-87 | AES-256-GCM | 1.768 ± .461 | 1.667 | 1.715 | 16.573 | 21.526 |
| HA | Per-site H1 or H2 | As selected | AES-256-GCM | 1.663 ± .205 | 1.653 | 1.695 | 16.536 | 20.619 |

[Persistent trials](training.csv) · [Fresh trials](fresh.csv) · [Scaling](scale.csv) · [All distributions](summary.csv) · [Paired differences](paired.csv) · [Intervals and effect sizes](effects.csv) · [Pareto membership](pareto.csv)

![Training time](figures/seconds.png)
![Protocol overhead](figures/protocol_bytes.png)

HA tests a site-level policy chosen before connection setup. At least 0.3% confirmed positives in a site's **training** days triggers H2. Otherwise use H1. Zero to three sites per seed received H2. This illustrative rule requires trusted historical labels and may reveal a site's risk category. It stays fixed during the fit. It does not renegotiate based on a live user score. It added cost relative to H1 with no demonstrated prevention benefit. It is unsuitable where every participant must use H2.

### Detection and timing interpretation

Every profile had the same five-site mean accuracy **99.9167%**, balanced accuracy **95.361%**, precision **83.913%**, recall **90.779%**, F1 **86.678%**, trapezoidal PR area .951339, average precision .951423, ROC area .999661 and FPR .0567%. Mean TN, FP, FN, TP were 83,737.5, 47.5, 22.5 and 221.5. Always benign achieves 99.710% and catches no malicious days. Security preserves the classifier's output. Separate policy thresholds can change decisions.

Relative to S2, H1 added .0673 s on average (95% paired t interval −.0263 to +.1610). S4 added .0278 s (−.0944 to +.1500). S6 added .0337 s (−.0521 to +.1195). H1 added .0247 s versus S0. Lower observed means than plaintext are consistent with scheduling variation. Outliers are retained, including S1 seed 71 at 3.527 s and H2 seed 71 at 2.966 s. The H1 mean paired percentage change versus S0 is +2.17%. Averaging per-seed percentages differs from dividing means.

The [Pareto table](pareto.csv) minimizes mean wall time and bytes after filtering mandatory properties. S4 and S6 are nondominated among PQ exchanges. S4 minimizes both measured costs in the PQ-authenticated subset. Requiring hybrid exchange in that subset favors H1. This rule does not rank signature strengths as interchangeable. A stricter mandated profile overrides timing.

All intervals describe variation over paired seeds or microbenchmark repeats on this host. Sample SD uses n−1. Raw paired deltas use configuration minus reference. Standardized dz divides by the SD of paired differences when nonzero. Percentage change is relative to S0 or S2 within each seed. No multiple-comparison significance claims. Timing and statistical uncertainty for the previous fixed models are separate from new-account or new-period uncertainty.

### How time was measured

Apple M2, eight cores, 16 GiB, macOS. The parent runs site threads with at most five concurrent fits. A separate spawned process runs the trusted server. Each site connects to its own loopback TCP port. Each worker receives one matrix and the shared ensemble. Model bytes cross TCP in both directions. A control pipe carries settings, addresses and diagnostics. A single trusted preparer sees all input records. No WAN, isolated site hosts, secure aggregation or private preprocessing.

The wall timer starts before local matrix construction and connections. It ends after final redistribution, client reconstruction and UBJ export. Listener, certificate and context setup, process launch, feature extraction, threshold checks and evaluation are excluded. One untimed round warms each profile per client count and connection policy before its first measured run. S0 seed 17 also captured four small update samples locally. Per-seed order was shuffled reproducibly. No session tickets or reuse across fits. Fresh reconnects every round. No in-session key rotation. Session closing frees sockets after the bounded final message. The lab does not test graceful TLS shutdown.

Client fit, encode and decode seconds sum across workers. Aggregate time includes tree-count checking and Flower append. Transfer time sums per round the broadcast-to-last-read interval and longest individual upload-to-receipt interval plus final broadcast. It overlaps fitting on other sites. Connect time sums client TCP setup and handshakes. Handshake time sums server TLS calls. Never add these to wall time. CPU sums process time over both processes, normalized to one core. Peak resident memory samples summed RSS every 20 ms, including imported libraries and possibly double-counting shared pages. Wire bytes count both directions at the server BIO or plain socket, excluding TCP/IP and the control pipe. Decimal MB. Identical 58-byte application headers include a run identifier, site, sequence, direction, length and SHA-256 checksum. TLS authenticates the header and data. No authentication in S0.

[Scaling](figures/scale.png) uses seeds 17, 29 and 43 and 3, 5, 7 and 10 department clients. Five-site points reuse the primary runs. At seven clients 119 trees finish a rotation. Others use 120. H1 took 2.685, 1.168 and .916 s at 3, 7 and 10. Fewer passes per observation make larger counts faster under this budget. Security effects cannot be inferred from these different training loads.

## Component results

[Primitive trials](micro.csv) use four genuine site updates of 2,583–3,322 bytes, 30 timed repetitions after warmup, shuffled order. KEM operations are independent of message length. [TLS trials](echo.csv) open 30 new connections per fixed profile and exchange all four records each time. Count handshake and full-session bytes once per trial. Empty cells mean unavailable or inapplicable. Component clocks do not isolate TLS record internals. CPU includes setup and correctness checks. RSS samples reflect the whole microbenchmark process. The component and service measurements shared the host for part of their execution.

| Operation | Measured means | Size |
|---|---|---|
| AES-128 / AES-256 / ChaCha | Encrypt 2.27 / 2.85 / 5.56 µs, decrypt 1.59 / 2.18 / 3.69 µs | 28 B nonce and tag in standalone test |
| ML-KEM-768 / 1024 | Encapsulate 16.54 / 22.42 µs, decapsulate 22.71 / 30.44 µs | 1,088 / 1,568 B ciphertext |
| HQC-192 | Encapsulate 2.893 ms, decapsulate 4.424 ms | 8,978 B ciphertext |
| ML-DSA-65 / 87 | Sign .596 / .653 ms, verify .118 / .185 ms | 3,309 / 4,627 B signature |
| SLH-DSA-SHA2-192f | Sign 17.415 ms, verify .916 ms | 35,664 B signature |

HQC-192 and SLH-DSA were tested only as components. There is no full training-time estimate for them. ML-KEM and ML-DSA had lower measured costs for the compared operations. Different providers may have different optimizations. Server handshake means for S2, S4, S5, S6, H1 and H2 were .874, 2.168, 2.712, 1.010, 2.102 and 3.163 ms. No extra KEM timer was inserted into TLS.

## B. Access enforcement

[Validation](alpha.csv) used one continuous causal state per user within each window. Map the raw validation F1 cutoff to .70 with two linear segments. Use the larger of current risk and its exponentially weighted moving average. Reset state at each split. For each alpha choose the validation F1 cutoff per seed, then select a common alpha by highest mean validation F1. Alphas .10, .25, .50, .75 and 1.00 gave .86456, .87496, .87878, .87801 and .87310. The revised policy maps the selected risk cutoff to .70. No test labels were used to tune alpha or cutoffs.

[Service replay](policy.csv) processed all 84,029 days for each seed and policy. One 4 KiB synthetic request represents one active day. Inputs and account histories were available before timing. Inference, policy and local crypto are timed. The earlier [eligibility proxy](../validation/AEE.md) routes adverse behavior to at least step-up, with missing history denied. Simulated successful approval for every challenge holds authentication outcomes constant. An explicit simulated administrative review reinstates denied accounts before their next request. Identity verification, review time and human MFA latency are outside the timer.

| Policy | Mean µs | Enforcement µs | Benign denials | Malicious days denied | Unnecessary challenges | Insiders flagged / 18 |
|---|---:|---:|---:|---:|---:|---:|
| Static AES-128 | 46.74 | 2.87 | 0 | 0 | 0 | 16.8 |
| Static AES-256 | 45.66 | 3.00 | 0 | 0 | 0 | 16.8 |
| PR four tiers, α=.25 | 50.72 | 7.09 | 53.4 | 224.5 | 76.4 | 16.8 |
| Revised gate, α=.50 | 48.40 | 4.45 | 45.5 | 222.8 | 1,611.0 | 16.9 |

Static arms record alerts but release all records. Original tier 3 labels a challenge without enforcing proof. Counts for that arm are requested labels. The revised gate requires a one-use simulated grant. Benign denial rates were .0637% and .0543%. Malicious denial rates were 92.01% and 91.31%. First positive to first denied positive averaged .217 and .226 calendar days among affected accounts with at least one such denial. Detection and denial occur on the same day by design. These are retrospective policy outcomes. They do not establish real incident prevention.

The [300-trial cascade check](cascade.csv) measured a 32.85 µs mean for the submitted dual AEAD and HMAC path versus 12.46 µs for derived AES-256 and 10.13 µs for the revised approved path. We found no measured benefit warranting the extra layers. The challenge burden alone argues against automatic deployment.

## C. Combined evaluation

[Combined results](integrated.csv) join by seed and keep training seconds separate from service latency. The first four arms are unprotected, classical S2, PQ S4 and hybrid H1 delivery. For the fifth, use H1 with eligibility and the revised EWMA gate. At the decision level accuracy becomes 99.9206%, balanced accuracy 95.63%, F1 .8721, precision .8444 and recall .9131. The decision change comes from post-processing. The timing comparison reuses the matched measurements. A separate [direct H1 check](delivery.csv) applies the gate to freshly delivered scores. This check ran during data preparation and its timings are excluded from rankings.
