# Explaining FLMAIDS security to a supervisor

## A two-minute explanation

Imagine a finance department has just trained a decision tree. It wants to send the tree to the global server without sending its employees’ activity records. An outsider might read the update, change it or pretend to be a participating department. We use three different tools to address those risks.

First, the client and server need shared secret material. **ML-KEM**, short for Module-Lattice-Based Key-Encapsulation Mechanism, helps establish it. One side publishes a key. The other side uses that key to create a shared secret and a small package called a ciphertext. The holder of the private key uses the package to recover the same secret. TLS derives the traffic keys from the handshake secrets.

Second, both endpoints need to prove who they are. **ML-DSA**, short for Module-Lattice-Based Digital Signature Algorithm, signs the handshake transcript. Each side verifies the other’s signature using the public key in a trusted certificate. This binds the negotiated connection to the expected identities. A signature alone cannot keep the model confidential.

Third, **AES-GCM**, or Advanced Encryption Standard in Galois/Counter Mode, protects the actual bytes. It creates encrypted data and an authentication tag. An invalid tag makes the receiver reject the record. Each encryption needs a unique nonce under its key. TLS handles that bookkeeping for us. The trusted server decrypts the submitted trees, combines them and sends the updated model back through the protected connections.

**Hybrid post-quantum TLS** combines two key exchange methods. In one configuration we use the traditional X25519 exchange together with ML-KEM-768. Authentication is a separate decision. Our S6 uses classical signatures. Our H1 experiment keeps the same hybrid exchange and adds ML-DSA-65 authentication.

**SLH-DSA** stands for Stateless Hash-Based Digital Signature Algorithm. It is the standardized signature scheme derived from SPHINCS+. It relies on hash functions and offers a different mathematical basis from ML-DSA. We measured its signature size and processing cost separately. **HQC** is a code-based alternative for establishing secrets. Compare HQC with ML-KEM and SLH-DSA with ML-DSA.

**QFT** means Quantum Fourier Transform. It transforms the amplitudes of a quantum state and is used in quantum algorithms such as phase estimation. Our security software runs on ordinary computers. Adding a QFT operation between encryption steps would have no defined security purpose in our protocol.

## What to say if challenged

**What does PQS mean?** Say post-quantum cryptography, abbreviated PQC, for the overall field. Use post-quantum signatures when discussing ML-DSA and SLH-DSA specifically.

**Do we need a quantum computer?** No. These schemes run on classical hardware and are designed to resist known threats from future quantum computers. Timing tests cannot prove that security assumption.

**Why not use all the algorithms together?** Key establishment, authentication and bulk encryption solve different problems. Combining multiple algorithms for the same job requires a supported protocol and incurs costs. We test those costs separately.

**What is adaptive here?** Static transport gives every site the same profile. Our site-adaptive experiment selects a profile before training from historical site prevalence. The separate cloud policy evaluates an individual account’s current and previous behavior. A monitored user and an authenticated training site are different identities.

**Does stronger encryption improve accuracy?** A correctly delivered update has the same bytes. Accuracy should remain the same. We check this experimentally. Encryption cannot guarantee that an authenticated client trained honestly.

**What should we report?** State average time, communication bytes and the security properties actually negotiated. A lower mean on a noisy laptop does not demonstrate that encryption accelerates training.

## Reading

[NIST AES-GCM guidance](https://csrc.nist.gov/pubs/sp/800/38/d/final) · [ML-KEM](https://csrc.nist.gov/pubs/fips/203/final) · [ML-DSA](https://csrc.nist.gov/pubs/fips/204/final) · [SLH-DSA](https://csrc.nist.gov/pubs/fips/205/final) · [TLS 1.3](https://www.rfc-editor.org/rfc/rfc8446) · [Hybrid TLS](https://datatracker.ietf.org/doc/draft-ietf-tls-ecdhe-mlkem/) · [IBM QFT](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.circuit.library.QFTGate)

## A 30-second results statement

“We used FedXgbBagging with five clients. Each client adds one tree per round, so 24 rounds give 120 trees. Across ten seeds every security configuration preserved the same model predictions. The baseline accuracy was 99.917%, but the malicious-day F1 score of 86.68% is more informative because nearly all days are benign. Our preferred hybrid uses X25519 plus ML-KEM-768 for establishing keys, ML-DSA-65 for authentication and AES-256-GCM for records. It averaged 1.619 seconds per training run. We chose it for its security properties. We cannot claim that it was statistically faster.”

**A concrete example.** In our component tests an ML-DSA-65 signature occupied 3,309 bytes. An SLH-DSA-SHA2-192f signature occupied 35,664 bytes. That matters when creating connections. TLS authenticates the handshake and then uses compact authentication tags on records. It does not attach a new digital signature to every tree.

**Terms that sound similar.** AES is the cipher. GCM is its authenticated mode. TLS is the protocol deciding how endpoints authenticate, establish secrets and protect records. PQC names a family of algorithms. QFT describes a transformation on a quantum state. QKD requires a different physical key-distribution system. The ML in ML-KEM and ML-DSA stands for module-lattice.
