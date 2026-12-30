# Research datasets

[Five independent synthetic companies](../synthetic/companies_v1/README.md) · [Study 24 results and graph](../results/24_companies/README.md)

## Live application · five independent departmental clients

[Department datasets and generation protocol](../synthetic/departments/README.md) · [Optimized application](../results/15_application/README.md) · [Original Bagging vs Cyclic](../results/14_synthetic_clients/README.md) · [Figure](../results/14_synthetic_clients/comparison.png) · [Ten paired runs](../results/14_synthetic_clients/runs.csv)

HR, Finance, IT, Operations and Sales have independent synthetic employee populations. The earlier comparison used 120 trees per method. Its results are separate from the primary CERT detector and the L1/L2 workflow studies.

## Archived supplementary workloads

The two generators use seed **42026** and the frozen blend seeds 17, 29, 43, 59, 71, 83, 97, 107, 127 and 149. The public CSVs contain synthetic employee aliases and request fields or exchange metadata. Private inputs and intermediate files stay under the original local paths. No CERT account mapping, employee predictions, cryptographic keys or model payload bytes are included.

| Dataset | Full CSV | Sample | Generation code |
|---|---|---|---|
| L1 · 84,029 requests | [synthetic/l1_requests.csv](l1_requests.csv) | [synthetic/l1_sample.csv](l1_sample.csv) | [src/workloads/access.py](../src/workloads/access.py) |
| L2 · 45,000 exchanges | [synthetic/l2_exchanges.csv](l2_exchanges.csv) | [synthetic/l2_sample.csv](l2_sample.csv) | [src/workloads/transport.py](../src/workloads/transport.py) |

Open **Raw** or **Download raw file** for large CSVs. L1 contains the single request population used across seeds. L2 combines 50 logs of 900 exchanges each. The payload column identifies a local file, not its contents. [Evaluation outcomes](../results/13_two_layer/README.md) are separate from these records.

Run `python -m scripts.demo_index` from the repository root to rebuild the catalog and [histograms](../results/13_two_layer/latency_histograms.pdf) from public records. With the archived private logs, add `--export` to reproduce the public CSVs. The exporter reads the existing `results/synthetic_private/` files without changing generator paths or running training.

## L1 · [request example](l1_sample.csv) · [generator](../src/workloads/access.py)

One synthetic request follows each of the 84,029 chronologically ordered test observations. The example contains the first 60 requests, without predictions. The schedule follows observed activity and synthetic permissions and intent are independent of CERT labels and predictions.

| Field | Meaning |
|---|---|
| employee, timestamp | Local employee alias in first-appearance order and 09:00 the next calendar day, dataset clock |
| resource, sensitivity | Portal 1, case 2 or vault 3 sampled with probabilities 65%, 25%, 10% |
| permission, authenticated | Stable maximum sensitivity drawn uniformly from 1–3 per employee and simulated authentication with 98% success |
| malicious | Independent 2% misuse draw, including misuse of valid credentials |
| authorized | Oracle allows authenticated, sufficiently privileged requests with legitimate purpose |
| mfa_success | Simulated verifier outcome if challenged, 99% success for legitimate purpose and 25% for misuse |

The two oracle columns are stripped before enforcement. The verifier outcome only affects a requested step-up. Each local policy file contains the prior completed day's prediction and risk in request order. The original validation raw cutoff maps to 0.70 using [calibrate](../src/security/access.py). Per-user EWMA weights the current calibrated score by 0.75 and retains 0.25 of previous state. Initialize at the first score, then use the larger of current and smoothed scores. Test state starts empty. No same-day or future observations enter a morning request.

Unauthenticated or insufficiently privileged requests are denied and revoked regardless of risk. Otherwise the inclusive thresholds for monitor, step-up and revoke are 0.20/0.45/0.70 (lenient) or 0.10/0.30/0.55 (strict). Below the first threshold allow. Failed step-up blocks release. Revocations invalidate session keys and grants, with simulated administrator reinstatement before a subsequent day. No external MFA or identity provider is contacted. The 4 KiB in-memory gate performs real AES-256-GCM round trips on grants, using fixed session keys or tier-derived keys at levels 2 and 3. The timer covers enforcement including simulated approval and crypto, excluding risk construction, human delays, administrator actions and networking.

## L2 · [event example](l2_sample.csv) · [generator](../src/workloads/transport.py)

All five clients and the server are trusted. The event schedule is synthetic and payloads are serialized from real frozen XGBoost checkpoints. Each component preserves its ordered five-tree rounds. One tree per slot is uploaded. The previous ensemble prefix is downloaded, empty on the first round. Client indices are replay slots. These are UBJ reserializations, so their sizes differ from the training harness. No classifier is trained on these events.

| Field | Meaning |
|---|---|
| seed, mode, component, round, client | Checkpoint seed, connection arm, zero-based component, one-based local round and client |
| payload | Key for local files `<seed>/<component>-<round>-<client>.up` and `.down` |
| upload_bytes, download_bytes | Serialized lengths before framing |
| expired, reconnect, status | Scheduled expiry at round 16, new connection after round 1, and verified full/resumed or continuing open status |
| delay_ms | Seeded 0 or 1 ms client read hold after submitting the downlink, a delay simulation on loopback |
| handshake_ms, exchange_ms | Slower peer's TLS setup when opening, and complete exchange time from socket setup or reuse through verified upload, excluding context provisioning and close |
| connection_bytes | Server TLS BIO read plus write volume for the connection on its first row, zero on continuing rows |

The sample includes 85 events for seed 17 in C. The private CSVs cover every event. Component starts and simulated expiry discard contexts, tickets and links and require fresh mutual authentication. This is a scheduled reset. Real expired-ticket rejection is separately tested in [test_team.py](../tests/security/test_team.py). The matched schedules use one shuffled arm order per seed. D repeats the corresponding B/C transport while adaptive keys are evaluated separately in L1. There are no client threat labels or changes to TLS strength. Session randomness and latency vary across executions.

## Reproduction

Follow the [existing study environment](../docs/paper/METHODS.md) and [blend prerequisites](../docs/blend/README.md) for local CERT caches, blend checkpoints, saved probabilities, selected 90-tree models and OpenSSL. Run from a separate checkout with those private inputs. The following commands regenerate the supplementary files only. Allow roughly 1 GB for local model slices. The report command alone uses public aggregates.

```sh
export OMP_NUM_THREADS=1
bash scripts/build_security.sh
python -m src.workloads.transport
python -m src.workloads.access
python -m src.workloads.inference
python -m scripts.two_layer
```

## Interpretation and consistency audit

**Independent ground truth** means independent of model scores and CERT labels. Authorization deliberately depends on authentication, permission and simulated misuse. The oracle and the policy share the mandatory checks. The simulated MFA outcome depends on misuse, so it is evidence from the simulated verifier and cannot establish real MFA performance. Only one request per employee per day is generated. The next-day administrative reset means persistence of revocations across multiple requests is covered by a unit test, not measured by this replay.

Authentication and permissions alone blocked 268 of 1,726 simulated misuse attempts. Lenient and strict policies blocked 273.9 and 275.2 on average, respectively, including those 268. These are repeated decisions on one draw of synthetic labels. Ten detector seeds do not constitute ten independent request populations. The case with valid credentials and independent misuse is deliberately difficult for behavior-based controls.

**Timing scopes.** L1 CSV `infer_ms` is a single preliminary batch per seed repeated across policy rows. Use [inference.csv](../results/13_two_layer/inference.csv) for the matched five-pass benchmark. The fixed and adaptive gates share the same enforcement rules. L2 B and D-persistent share transport code, as do C and D-resume. Comparing these repeats estimates timing variation. A versus C isolates the reconnect policy. Wire overhead includes application framing and TLS in decimal MB. Each p95 shown is the mean of run-level percentiles. These serial loopback measurements exclude real packet loss, wide-area routing and concurrent production load.

Run `python -m scripts.audit_workloads` with the private replay artifacts to check both public examples, reconstruct L1 decisions from saved probabilities, and reconcile payload digests, session events, volumes and timing summaries against L2 logs. This read-only audit cannot recover individual L1 timings, which were retained as aggregates only. Public checks use `python -m pytest -q tests/test_workloads.py`. The [paired CSV](../results/13_two_layer/paired.csv) uses native units indicated by metric suffixes and counts per run.
