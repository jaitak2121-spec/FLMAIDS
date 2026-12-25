# 05 · How much does a cryptographic operation cost?

[Dashboard](../README.md) · [1,200 component samples](../../docs/paper/components.csv) · [Summary in µs](operation_us.csv) · [PNG](algorithms.png) · [PDF](algorithms.pdf) · [Arm timings](../06_security_comparison/README.md)

![First-tree operations](algorithms.png)

| Component | Measured operation | Mean µs |
|---|---|---:|
| AES-256-GCM | Encrypt / decrypt | 1.294 / 1.119 |
| X25519 | Exchange | 27.087 |
| ML-KEM-768 | Encapsulate / decapsulate | 13.785 / 20.067 |
| ML-DSA-65 | Sign / verify | 521.580 / 104.989 |

Each algorithm contributed 30 timed trials per seed after warm-up. Sample SD and Student intervals use ten seed means. The first tree is the message for symmetric encryption and signing. The TLS library negotiates each connection separately. Adding these primitive measurements does not give training time.

**Earlier coverage.** [Team components](../../docs/team/components.csv) include higher ML-KEM and ML-DSA profiles, SLH-DSA, HQC, ECDSA and ChaCha20-Poly1305. [Security microbenchmarks](../../docs/security/micro.csv), [earlier primitive costs](../../docs/validation/primitives.csv) and the [security gallery](../../docs/security/FIGURES.md) document other inputs, sample counts and parameter sets. [Krish’s contribution](../../hybrid_krish/README.md) reports its own prototype results.
