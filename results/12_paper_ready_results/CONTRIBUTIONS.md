# Contributions and evidence

[Dashboard](../README.md) · [Paper brief](FINAL_RESULTS.md) · [Provenance audit](../../docs/team/RECONCILIATION.md)

* **Jai Tak** coordinated the account-day baseline, aligned departmental experiments, parallel detector optimization, hybrid TLS and matched study. [Study report](../../docs/paper/REPORT.md)
* **Krish** contributed the balanced evaluation, four-tier AEE and hybrid prototype. The submissions retain their own timing conventions, methods and outputs. [Original AEE](https://github.com/jaitak2121-spec/FLMAIDS/tree/68ea19f82dcfa7086d27e62a27036cf722ca1c10/krish/README.md) · [Hybrid prototype](https://github.com/jaitak2121-spec/FLMAIDS/tree/68ea19f82dcfa7086d27e62a27036cf722ca1c10/hybrid_krish/README.md)
* **Anurag** contributed the shared federated and AEE workflow, causal employee EWMA and allow, escalate or deny flow. [PR #1](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) · [Shared implementation](../../flmaids/)

## Research contribution statement

We compared two client update schedules at equal tree count and equal training-row exposure. Five departments jointly trained one ensemble while retaining local training shards. A staged validation search identified a configuration that reduced fitting cost and exchange volume. The batch merger preserved ordered ensemble bytes across matched refits.

We then tested eight transport schedules against each frozen model. Verified resumption, measured payloads and complete fit timings quantify the difference between handshake savings and training savings. Two employee policies replayed the same calibrated decisions. This control isolated the cost of changing application keys from the cost of deciding whether to approve a request. The evidence supports keeping department transport independent of employee risk.
