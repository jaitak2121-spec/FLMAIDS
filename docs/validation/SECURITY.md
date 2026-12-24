# Communication security and overhead

## Tested boundary

[OpenSSL loopback](../../scripts/loopback.cpp) uses TLS 1.3 with mutual certificate authentication and checks both DNS identities against a temporary test CA. The [runner](../../src/validation/security.py) rejects a signed client with the wrong identity, constrains and checks the negotiated group, disables tickets, and verifies the exact echoed checkpoint bytes. Keys and certificates exist only in a temporary directory. Use a dedicated test CA. Hardware and software are listed in [timings](SPEED.md).

One discarded warmup precedes 30 fresh sessions for each model and group. The clock starts after TCP connect. Handshake includes a one-byte authenticated acknowledgement. Echo includes the saved seed 17 model and its return. BIO totals cover TLS records in both directions before local shutdown, excluding TCP/IP headers. [Trial data](tls.csv) · [Means and latency percentiles](components.csv)

| Checkpoint | Group | Handshake µs | Echo µs | Total µs | Mean TLS bytes |
|---|---|---:|---:|---:|---:|
| Bagging, 157322 B | X25519 | 805.61 | 353.43 | 1159.04 | 317514 |
| Bagging | X25519MLKEM768 | 959.45 | 408.28 | 1367.73 | 319780 |
| Cyclic, 135621 B | X25519 | 1522.07 | 540.65 | 2062.72 | 274068 |
| Cyclic | X25519MLKEM768 | 1051.83 | 319.57 | 1371.41 | 276334 |

Hybrid handshakes added about 2,266 bytes. Cyclic's reversed time ordering cautions against generalizing batch timings. The echo preserved every model byte, so both endpoints have identical prediction inputs. Checkpoint replay separately verified stored scores. Full training rounds did not use these sockets.

[Standalone trials](primitives.csv) use cryptography 50.0.2. Means over 30 trials after warmup were 63.14 µs for ML-KEM-768 key generation, 15.75 for encapsulation and 21.88 for decapsulation, with 1,088 ciphertext bytes. Shared values agreed. ML-DSA-65 key generation, signing the bagging checkpoint and verification took 121.71, 809.39 and 278.13 µs with a 3,309-byte signature. Changed messages were rejected. Hybrid TLS used classical ECDSA certificates. ML-DSA authentication was tested separately. [Request encryption](AEE.md) uses an independent ephemeral service key.

## Threat boundary

* TLS addresses on-path confidentiality, integrity and peer identity under trusted endpoints and CA. Deployment needs identity-to-site authorization, key rotation, revocation and auditable enrollment.
* Record protection does not provide round deduplication across reconnects. The previous [channel simulation](../../src/aee/channel.py) checks ordered messages within a process. Persistent round binding and crash-safe replay handling remain open.
* A valid participant can send harmful updates. No robustness guarantee against poisoning, server compromise or malicious clients follows from TLS. Signatures authenticate bytes, not training behavior.
* The server can inspect trees, parameters, sizes and summaries. Secure aggregation hides supported individual contributions. Ordinary concatenation requires visible trees. Differential privacy requires clipping, calibrated noise and privacy accounting. Neither is enabled.
* Hybrid key establishment combines classical and standardized post-quantum techniques in software. Quantum key distribution uses specialized physical infrastructure. This experiment has no QKD equipment or end-to-end post-quantum authentication.

See [standards and related work](RELATED.md).
