# Prior work and contribution

Targeted literature review. Evidence is limited to the cited publications and documentation. This is not an exhaustive novelty search.

| Source | Relevance |
|---|---|
| Gupta et al., [MAIDS](https://doi.org/10.1007/s10586-023-04263-9), Cluster Computing 27, 6167–6184, 2024 | Eligibility and boosted classification for cloud access. The [adaptation](MAIDS.md) lacks its extended data. |
| Gupta et al., [FedMUP](https://doi.org/10.1016/j.asoc.2024.111519), Applied Soft Computing, 111519, 2024 | Direct precedent for federated malicious-user prediction with behavioral history and live information. |
| [FedAT](https://doi.org/10.1109/ICPADS67057.2025.11322968), IEEE ICPADS, 2025 | Federated insider-threat detection and adversarial training on CERT. Different tasks require matched protocols. |
| Chen and Guestrin, [XGBoost](https://doi.org/10.1145/2939672.2939785), KDD 2016 and [Flower federated XGBoost example](https://flower.ai/docs/examples/xgboost-comprehensive.html) | Existing boosting, sequential client updates and server tree aggregation. |
| Li et al., [FedTree](https://proceedings.mlsys.org/paper_files/paper/2023/hash/3430e7055936cb8e26451ed49fce84a6-Abstract-mlsys2023.html), MLSys 5, 2023 | Federated decision-tree learning with coordinated split construction. |
| McMahan et al., [FedAvg](https://proceedings.mlr.press/v54/mcmahan17a.html), AISTATS 2017 and Li et al., [FedProx](https://arxiv.org/abs/1812.06127), MLSys 2020 | Parameter averaging and heterogeneous-client regularization. |
| Bonawitz et al., [Practical Secure Aggregation](https://doi.org/10.1145/3133956.3133982), CCS 2017 and [NIST SP 800-226](https://csrc.nist.gov/pubs/sp/800/226/final) | Aggregation confidentiality and formal differential privacy are separate goals. |
| [PQ-FLCom](https://doi.org/10.1016/j.iot.2026.101994), Internet of Things, 101994, 2026 | Prior authenticated post-quantum FL communication work. |
| [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final) | Access decisions require reliable subject, object and context attributes. |

[RFC 8446](https://www.rfc-editor.org/info/rfc8446/) defines TLS 1.3. [OpenSSL configuration](https://docs.openssl.org/master/man3/SSL_CONF_cmd/) documents supported groups. [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) covers ML-KEM, [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) ML-DSA. [NSA QKD guidance](https://www.nsa.gov/Cybersecurity/Quantum-Key-Distribution-QKD-and-Quantum-Cryptography-QC/) distinguishes physical key distribution.

The strongest candidate contribution is a paired account-day study tracing the cost of local training from elapsed time and detection through false denials, under explicit client skew and tree budgets. The algorithms, policy concepts and cryptographic primitives have prior art. Neither priority nor publication readiness is established.
