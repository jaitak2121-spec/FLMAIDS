# 06 · Static hybrid PQ-TLS and risk-adaptive hybrid PQAC

## Primary 900-tree transport

The 40 matched blend fits averaged 13.69 s (A) and 13.44 s (B) with persistent links, and 139.83 MB for either policy. The eight-arm tables below apply to the efficiency reference. [Primary study and data](../../docs/blend/README.md)

## Earlier study

[Dashboard](../README.md) · [80 measurements](../../docs/paper/transport.csv) · [Arm means](../12_paper_ready_results/security.csv) · [Statistical contrasts](../../docs/paper/summary.csv) · [Frozen suites](../../configs/security/suites.json) · [Methods](../../docs/paper/METHODS.md#transport-policy-and-trust-boundary)

All arms trained the same selected 90-tree ensemble on each of ten partitions with five trusted departments. The server checked complete ordered model payloads. Delivered checkpoint bytes and prediction vectors matched for every arm. Each run averages 94.61% balanced accuracy across assignments and 86.91% F1. Below, FL includes fitting and delivery. Handshakes measure server TLS wall time. CPU values sum client and server process time as a percentage of wall time. Decimal MB exclude network headers.

| Study code | Setup | Mean FL s | MB / run | Full / resumed ms | Mean CPU |
|---|---|---:|---:|---:|---:|
| S0 | Plain loopback control | .711 | 10.011 | — | 313% |
| S1 | Classical TLS, persistent | .688 | 10.039 | 1.58 / — | 319% |
| S2 | Lattice TLS, persistent | .680 | 10.185 | 3.35 / — | 324% |
| A1 | Full hybrid handshake each round | .764 | 12.872 | 2.68 / — | 330% |
| **A2** | **Persistent hybrid** | **.700** | **10.185** | 3.95 / — | 319% |
| A3 | Hybrid, verified PSK each reconnect | .724 | 11.435 | 3.78 / .575 | 321% |
| B1 | Adaptive employee policy, persistent | .696 | 10.185 | 3.73 / — | 320% |
| B2 | Adaptive employee policy, reconnect | .719 | 11.435 | 3.93 / .573 | 321% |

![Full and resumed handshakes](../../docs/paper/handshake.png)

A1 made 900 full connections over ten seeds. A3 and B2 made 50 initial connections and verified 850 resumptions apiece. A2 and B1 kept five links per run. One employee’s alerts never changed the cryptographic policy of their department. Both schedules recovered identical payloads. The adaptive encryption work occurs during the separate [employee replay](../07_ewma_and_access_control/README.md).

* **Persistent** B1 minus A2 averaged −3.73 ms with paired 95% interval [−11.40, +3.94].
* **Reconnected** B2 minus A3 averaged −5.13 ms [−41.02, +30.76].
* **Fresh versus resumed** A3 saved .040 s relative to A1, while persistent A2 used 1.249 MB less than A3. The common layer permits fixed departmental security with either employee policy.

[Secure FL PDF](../../docs/paper/security.pdf) · [Handshake PDF](../../docs/paper/handshake.pdf) · [Traffic PDF](../../docs/paper/traffic.pdf) · [Process memory PDF](../../docs/paper/secure_memory.pdf) · [Previous 120-tree measurements](../../docs/final/transport_seeds.csv) · [Hybrid study audit](../../docs/security/REVIEW.md)
