# One-minute briefing

“We tested whether extra encryption work helps once the five participating departments and the server are trusted. Each department trains one tree in parallel from the current ensemble. The server appends the five updates in order. We repeated seven transport conditions for each of ten department assignments.

Only 244 of 84,029 test days were malicious. Always predicting benign would score 99.71% accuracy and miss every attack. We therefore report balanced accuracy alongside precision, recall, F1 and the actual number of false denials. We preserved that imbalance and chose thresholds on earlier months.

With 120 trees we averaged 95.55% balanced accuracy. We stopped about 222 of 244 malicious days at a cost of 45 false denials. The separate 900-tree blend reached 99.02% balanced accuracy on three previously tested seeds and took about 20 seconds per fit.

Both approaches delivered the same models. Keeping connections open used 16.52 MB per run. Resuming every round used 18.20 MB. A resumed handshake took around six-tenths of a millisecond, but training still took around 1.45 seconds.

Our recommendation is to keep authenticated hybrid TLS open, use resumption for interruptions and let employee risk control access. Extra per-request keys did not change whom we stopped. The next test should use an unseen time window, real network delays and realistic authentication outcomes.”

## Likely questions

* **Why different from Krish?** His experiment holds out users across overlapping dates. Ours holds out future dates. His balanced and F1 scores use different cutoffs. We evaluate both at one locked cutoff per seed.
* **Where is the post-quantum component?** The first TLS handshake combines X25519 and ML-KEM-768 with ML-DSA-65 peer authentication. AES-256-GCM protects records. Session tickets carry the earlier authentication forward.
* **What does a denial mean?** The simulator blocks a synthetic request after the day closes. We cannot claim it prevented a real incident.
* **What did we preserve?** The original contributor code, tables and history. The new results have their own files and are under review.
