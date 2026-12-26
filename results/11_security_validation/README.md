# 11 · Security checks and regression evidence

## Primary blend validation

All 40 runs reproduced the archived model predictions. The two reconnect arms verified 17,400 resumptions. Testing of the earlier efficiency study is summarized below. [Primary study and data](../../docs/blend/README.md)

## Earlier study

[Dashboard](../README.md) · [Run regression tests](../../docs/paper/METHODS.md) · [Verification notes](../../docs/paper/REPORT.md#verification) · [Source checks](../../tests/security/test_paper.py) · [Transport evidence](../../docs/paper/transport.csv) · [Threat boundaries](../../docs/team/VALIDATION.md)

The paper branch checked all 80 training results against the same per-partition checkpoint and test predictions. All five delivered models matched. Every one of the 1,700 expected resumed handshakes verified reuse. The replay matched all 840,290 E5 and E6 decision and prompt pairs. Local prediction caches and temporary PKI material remain private.

| Verification area | Evidence |
|---|---|
| TLS failures and authenticated ciphertext | [Identity, suite, signature, AEAD and framing tests](../../tests/security/test_phase.py) |
| Session management and authorization | [Live PSK, expiration, rotation, ordering, approval and revocation tests](../../tests/security/test_team.py) |
| Data checks and protocol freeze | [Target tests](../../tests/security/test_target.py), [earlier alignment](../../tests/security/test_final.py), [new study](../../tests/security/test_paper.py) |
| Research workflow | [Main suite](../../tests/), [Krish's tests](../../krish/tests/), [hybrid tests](../../hybrid_krish/tests/) |
| Earlier evidence | [Security checks](../../docs/security/checks.csv), [policy matrix](../../docs/security/properties.csv), [experiment review](../../docs/security/REVIEW.md) |

The replay checks cover identity mismatches, stale tickets, revocation in the employee simulator and duplicate updates. Component corruption checks and frame-level tests have their own scope. The TLS harness uses temporary credentials and in-memory ticket state. Production revocation distribution and durable replay tracking require deployment-specific validation. The [current test log](TESTS.md) lists suite outcomes and warnings.
