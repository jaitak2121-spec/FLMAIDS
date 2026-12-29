# Application demonstration and experimental methods

[Matched evaluation](../../results/18_release/README.md) · [History study](../../results/16_audit/README.md) · [Original results](../../results/15_application/README.md) · [Paper corrections](CORRECTIONS.md) · [Source](../../src/application/system.py)

## Start here

Use the repository root on Apple Silicon macOS with Python 3.11, Xcode command line tools, Homebrew OpenSSL 3 with X25519MLKEM768 and ML-DSA-65 support, and libomp. The existing native harness expects OpenSSL at `/opt/homebrew/opt/openssl@3`. The launcher compiles a local dynamic library. It requires permission to bind loopback sockets. The supplied synthetic CSVs and aggregate reference digests suffice. No CERT download, external server or private certificate is needed.

```bash
brew install openssl@3 libomp
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
bash scripts/flmaids.sh
```

Open the printed file address in a browser. The [offline dashboard](../../results/18_release/dashboard.html) is a self-contained run snapshot. On GitHub, download the HTML first. It shows actual five-site traffic, completed training steps, site alerts, daily risk, decisions and verified handshake counts. The client filter scopes the chart and event log. Training replay and the CSV download cover all sites. The interface updates after a run completes. It does not connect to an external service.

The default uses seed 17 and requires the saved model, predictions and validation cutoff to match before writing `results/local_demo/dashboard.html`. Expect 88,738 training days, 48 rounds, two model deliveries per client, 5 full and 20 resumed connections, 122 alerts and 87 true positives. No review proof is supplied. There are 124 direct denials and 1,831 total denied days. Try `bash scripts/flmaids.sh --simulate-review` for a separate run with successful simulated approvals. For seed 17 it restores 73 sessions and denies 308 days. No external MFA provider, entitlement directory or human reviewer is connected.

**Reproduction.** Run `bash scripts/reproduce_release.sh` from the repository root. The script creates an isolated results directory, repeats the searches and locked evaluation, reproduces the prefixes and scenarios, runs all seven security modes, writes a dashboard and rebuilds plots and tables. Default CERT evidence is copied from the frozen public CSV. The optional `--with-cert` flag requires the [private feature cache and frozen reference artifacts](../../src/application/cert_comparison.py). To regenerate just the published figures and tables use `FLMAIDS_OUTPUT=results/18_release .venv/bin/python -m src.application.release_report`. To compile the supplied supplement use `cd results/18_release && tectonic paper.tex`. After building the native library, run `.venv/bin/python -m pytest -q tests` from the repository root.

**Boundaries.** Trusted departmental workers run in one process using loopback TLS. Each worker trains on its department file. Local feature records stay with the worker. The offline evaluator receives scores and labels and the dashboard displays aggregates. Test behavior is synthetic. The [current protocol](../../results/18_release/README.md) supersedes the archived demonstrations below.

## Previous 240 vs 480 tree demonstration

```bash
bash scripts/final_demo.sh
bash scripts/final_demo.sh simulated
```

Both commands train the same five-site Bagging ensemble, verify global model and score digests and issue the same 140 alerts at seed 17. The first run supplies no recovery proof and blocks 2,256 days. The second simulates favorable independent MFA and administrator checks at the next eligible low-risk request. It blocks 291 days and preserves the 142 direct denials. The difference measures simulated review availability. It does not establish that every restoration was appropriate.

The [employee gate](../../src/application/recovery.py) requires a full day since the latest revocation, a current Tier 1 request, two scoped proof signatures and a new session key. The standalone demo uses synthetic service events and in-memory state. Restarting the demonstration resets the world. No external credentials or identity service are involved. TLS ticket resumption applies to the FL connections and cannot clear an employee hold. [Security results and limitations](../../results/17_review/README.md) include the change in malicious access from each workflow. Run `bash scripts/reproduce_review.sh` to evaluate the complete client study in a fresh directory.

## Earlier demonstrations

Run `FLMAIDS_OUTPUT=results/16_audit bash scripts/demo.sh` to reproduce the history study. The terminal is the live interface. Watch the five training counts, component progress, synthetic user scores, decision examples and verified delivery totals. The history-enhanced run at seed 17 returned **168 alerts, 99 true positives, 21,871 true negatives and 2,499 blocked days**. Of these, 2,328 were below the daily deny tier. Five full handshakes and 15 verified resumptions delivered 23.56 MB. See the [feature audit and error breakdown](../../results/16_audit/README.md). Run `bash scripts/reproduce_audit.sh` for a new isolated study.

For the original application, run `bash scripts/demo.sh` with FLMAIDS_OUTPUT unset. Seed 17 should return 201 raw alerts including 83 of 154 malicious days, 21,822 true negatives, five full handshakes and 15 verified resumptions on the tested environment. The demo returns a nonzero exit on a model, prediction or validation cutoff mismatch. Machine or library changes can cause byte-level differences. Investigate those differences before accepting new digests.

## Original application and retained controls

1. [Five clients](../../synthetic/departments/README.md) read separate files in worker threads. Local preprocessing excludes identity, label, scenario and timestamps from predictors. HR has 11,676 rows, Finance 17,768, IT 25,120, Operations 47,882 and Sales 31,270. The 506 employees produce 133,716 active days with 941 simulated malicious days. Incident draws precede behavior. Ordinary bulk work can overlap misuse. Day-end outcomes do not forecast the next day.
2. The trusted coordinator sends the current component to each participating client. Bagging workers concurrently fit local deltas using only their own training matrix. [Ordered aggregation](../../src/paper/merge.py) appends the returned trees. Cyclic updates one client at a time. Each component contributes 24 trees per client. Final components go to all five peers and each acknowledges the received digest.
3. Worker and coordinator endpoints are in one process with actual TCP sockets restricted to loopback. Models and updates traverse TLS, while orchestration and offline evaluation use shared memory. The evaluator can inspect labels, scores and simulated identities. This is logical locality without host isolation, secure aggregation or differential privacy. It assumes trusted participants.
4. Test scoring uses the actual delivered models. A validation-only raw F1 cutoff maps to risk 70. Initialize each employee at the first observation, then update the causal mean with 25% current evidence. Use the maximum of the current calibrated score and that mean. Test history starts empty for EWMA. Feature histories carry prior active days forward. Raw classifier alerts, temporal tiers and persistent account decisions are reported separately.
5. Each employee-day supplies one local 4 KiB resource decision. Below 20 allow, from 20 monitor, from 45 hold for step-up, and from 70 revoke and deny. No automatic MFA success. Tier 3 rotates the adaptive key cache and withholds data. Tier 4 records a local revocation and computes an HMAC token. Revoked accounts remain blocked for the replay. There is no recovery operator, external identity provider, delivered SOC notification or evidence of memory zeroization. These are simulated behavioral decisions for assumed eligible users. Real permissions must be checked separately.
6. The default gate protects permitted resources with AES-256-GCM and a fresh per-run key. The adaptive control uses the contributor engine's cached AES-128-GCM at tier 1 and HKDF-derived AES-256-GCM at tier 2. No protected data is delivered on a challenge or denial. The employee workflow has no dependency on the older synthetic request or communication datasets.

## Original model selection

The [fixed grid](../../results/15_application/lock.json) lists feature family, maximum depth, positive weight, nominal rate and trees per visit. Each strategy has the same six 120-tree fits and two within-family probability averages per screening seed (211 and 223). The core uses the 48 existing causal inputs. Relative features add 16 residuals normalized by the square root of one plus the prior mean, five off-hours fractions, attachments per message and log bytes per message. Ratios use one plus the message or event count. Bagging divides shrinkage by the five contributors. Both methods use histogram trees, 90% row and column sampling, regularization 1 and base probability 0.5.

January–August 2025 supplies 88,738 training days. September–October supplies 22,884 validation days. Tuning excludes the November–December window before constructing features. Select the highest validation mean of F1 and balanced accuracy at the validation F1 cutoff, then average precision and configuration ID for ties. Apply the same ranking among single candidates for the equal-tree comparison. The two procedures select different models. Neither selects a test-optimal cutoff.

The [frozen choices](../../results/15_application/validation.csv) are Bagging components 0 and 5 (240 trees) and Cyclic components 1–4 (480). Equal-budget winners are 1 and 4 respectively. New seeds 17, 29, 43, 59 and 71 each recalibrate on validation only. Their 22,094 test days contain 154 positives. Account recurrence is allowed. The test window was used in earlier synthetic work. Variation across model seeds is not uncertainty across organizations. The 99.30% always-benign accuracy underscores the need for recall and F1.

The four [screening controls](../../src/application/controls.py) are fixed references. Centralized XGBoost and MLP pool synthetic training data only in that offline control. FedAvg and FedProx use separate shards, aggregate training moments for scaling, ten rounds and one local epoch. The MLP has 32 and 16 hidden units, batch size 1,024 and SGD rate 0.05. FedProx uses 0.1. Centralized XGBoost uses the repository's 120-tree default. These controls have different training budgets. Offline timing excludes feature generation, threshold selection and TLS. The tree study's inference timer includes deserializing local model copies. The controls use already loaded models.

## Security and measurement boundaries

The [native binding](../../scripts/secure_tls.c) verifies the peer name, CA, signature key family, negotiated group, cipher and session reuse. The default uses TLS 1.3, X25519 + ML-KEM-768, ML-DSA-65 authentication and AES-256-GCM. Early data is disabled. Fresh modes suppress tickets. PSK arms negotiate tickets on full connections, then require confirmed resumption. Tickets have a 300-second lifetime. An unexpected fallback fails closed. Recovery mode deliberately closes each connection after 12 exchanges, exercising 15 reconnects. This is planned reconnection, without automatic recovery from arbitrary network failures.

The seven modes share the optimized Bagging payloads for seeds 17, 29 and 43 in shuffled order. Each run has 180 local updates and ten final deliveries. Classical uses X25519 and ECDSA-P256 with PSK. Lattice uses ML-KEM-768 and ML-DSA-65 without PSK. The other five use hybrid TLS. Compare fresh with PSK under identical reconnect frequency. Adaptive uses the PSK schedule and changes employee key management only. Persistent keeps links open. Recovery is the demonstration default because it combines persistence with verification after interruptions.

FL seconds include local fitting, exchanges, aggregation and redistribution. Total seconds include local data loading, TLS contexts, FL, validation, inference and access processing, excluding startup, PKI generation and post-run comparison. TLS wire volume counts server BIO reads and writes, including framing and acknowledgements, excluding IP/TCP. Handshake time is the slower endpoint per connection. CPU measurements sum SSL read and write calls across both peers. A separate AES trial times raw encryption and decryption on the two final model components, with one warmup and 20 timed operations per component and seed. Neither timing should be subtracted from the other.

In the original study a material limitation is the 2,978 denied employee-days on average across the three security seeds. A single false alarm can propagate through the persistent hold. These are not 2,978 independent malicious detections. Use the system for demonstration and analyst review only.

## Repeat the original study without overwriting published runs

```bash
bash scripts/reproduce_application.sh
.venv/bin/python -m pytest -q tests
```

The first command creates an ignored output directory, selects on validation, evaluates both strategies and controls, verifies the temporal replay and runs the security comparison. It prints the path. For public figures alone use `python -m src.application.report` with the study environment. The original contributor test suites run in their own directories. The hybrid prototype requires an isolated pqcrypto 1.0.0 installation. No test requires enabling 0-RTT.

## Original verification record

A second execution from validation selection through the complete security comparison reproduced every validation row, locked choice, model digest, test score, curve point, risk count and policy decision digest. The classical control differed by 5–16 bytes per run with fresh credentials. The other six modes reproduced their wire totals. Runtime and CPU timing varied. The [application tests](../../tests/test_application.py) check local labels, prefix stability, validation selection, confusion counts, delivered artifacts and rejection of incorrect frame digests. The [security suite](../../tests/security/test_team.py) also checks expired tickets, key rotation and duplicate messages. These tests do not establish production readiness.
