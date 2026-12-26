# 09 · Two decision makers, two security responsibilities

## Primary deployment configuration

Use the 900-tree blend for detection with persistent hybrid TLS and verified PSK on reconnect. Five departments train the six ensembles with a total of 180 parallel rounds. The diagram below shows the earlier 90-tree example. [Primary study and data](../../docs/blend/README.md)

## Earlier study

[Dashboard](../README.md) · [Architecture PDF](../../docs/paper/architecture.pdf) · [Threat model](../../docs/paper/METHODS.md#transport-policy-and-trust-boundary) · [Frozen model](../../docs/paper/lock.json) · [Full security assumptions](../../docs/security/THREATS.md)

![Proposed architecture](../../docs/paper/architecture.png)

**Federated layer.** Every department retains its event records. Five trusted clients receive one common ensemble and independently add a local histogram tree to their training state. Each client sends only its new tree. The trusted server appends five trees in a fixed order. After 18 rounds each department holds a 90-tree model.

**Department links.** Use A2 during normal operation. Authenticate both sides with ML-DSA-65, negotiate X25519MLKEM768 and use AES-256-GCM. When a connection drops, use A3 after verified ticket acceptance and a fresh hybrid exchange. Never transmit an update as early data. The laboratory harness fails closed on a failed expected resumption. A deployment needs an approved full-handshake fallback and operational credential revocation.

**Employee layer.** The department scores a completed day locally. The employee service combines a causal score history with eligibility checks. E5 allows, monitors, requires additional approval or denies. E6 is available when policy requires extra key separation. Its key derivation did not change the matched outcomes.

The trusted simulator prepares the data centrally and computes training moments. The server sees each model update. The architecture offers training locality and authenticated delivery. Production secure aggregation, differential privacy, live authentication and adversarial training defenses remain future work.
