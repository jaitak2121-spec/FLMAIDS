# Reproduction and design

## Reproduce from the repository root

Use a disposable checkout, Python 3.11.15 and the locked dependencies. The measured platform is Apple M2, 16 GB, macOS, arm64, with OpenSSL 3.6.x, local sockets and Xcode command-line tools. The native helper uses Homebrew paths and a macOS dynamic library. Keep assertions enabled. The original CERT data are restricted. Do not publish the archives, extracted inputs, feature caches, checkpoints, individual predictions, ephemeral credentials or private logs.

~~~bash
brew install libomp openssl@3
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt -r configs/security/requirements.txt
uv pip check
bash scripts/paper.sh --summarize
~~~

This rebuilds all paper figures and estimates from aggregate CSVs. For training, provide the original r4.2.tar.bz2 in Downloads and answers.tar.bz2 in data/raw from [CMU SEI](https://www.sei.cmu.edu/library/insider-threat-test-dataset/). Allow 20+ GB free. Run **one** of these modes per clean checkout on an otherwise idle machine.

* `bash scripts/paper.sh --replay` trains the reference models and selected candidate, verifies the published lock and repeats evaluation, communication and employee experiments. Original search tables remain available for plots.
* `bash scripts/paper.sh --full` additionally repeats screening and selection. This replaces generated paper files locally. Runtime constraints depend on hardware, so a new search can select another configuration. Use replay for fixed-model replication. Neither mode automatically publishes changes.

For the tests, build the helper as below if only summarizing. The two contributor test suites require separate import contexts because the hybrid archive uses a different pqcrypto version.

~~~bash
bash scripts/build_security.sh
python -m pytest -q tests
python -m pytest -q krish/tests
uv pip install --target results/team/legacy 'pqcrypto==1.0.0' --no-deps
PYTHONPATH="$PWD/results/team/legacy" python -m pytest -q hybrid_krish/tests
~~~

## Provenance and differences

The audit started from 84d9945 on the final-validation branch, following 6d83fe5 on main. It inventoried the tracked tree, configurations and 45 reachable commits, traced the active trainers, data transformations, security code, reports and test suites. Original modules and archived outputs remain available. See [contributor reconciliation](../team/RECONCILIATION.md) and [earlier protocol](../final/PROTOCOL.md).

| Evidence | Meaning and scope |
|---|---|
| Original account model | Retrospective account labels. A different prediction unit. |
| [Daily benchmark](../daily/) | Early shared account-day models and curves. Different features and budgets. |
| [Krish](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/krish/README.md), [Anurag](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) | 62 features, held-out users with overlapping calendar dates, 7 organization silos and up to 210 bagged trees. Equal metric weighting leaves prevalence unchanged. The validation specificity and F1 cutoffs differ. Test ROC maxima are retrospective. |
| [Hybrid prototype](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/hybrid_krish/README.md) | Local cryptographic operations and cost model. The current protocol requires negotiated TLS and actual ticket reuse. No composite signature or early data claim. |
| [Integrated baselines](../team/MODELS.md) | Three previously studied seeds and EWMA .25 for the common detector comparison. Includes neural methods, FedTree and autoencoders. |
| [Earlier security comparison](https://github.com/jaitak2121-spec/FLMAIDS/blob/68ea19f82dcfa7086d27e62a27036cf722ca1c10/FINAL_COMPARISON.md) | Ten older 120-tree seeds and three archived 900-tree runs. A 900-tree blend averages six separate models of 120, 120, 180, 180, 120 and 180 trees, totaling 180 rounds, with different features and an F2 cutoff. |
| [Current lock](lock.json) | New department seeds, one day-end task, validation-only screening, rechecked checkpoints, eight live transports and a separate employee replay. The lock records configuration and per-seed thresholds. |

## Data controls

We used the supplied CERT r4.2 cached daily parquet and contributor feature cache. The [extractor](../../src/unified/daily.py) checks both archive digests, 32,770,222 source events and 7,323 answer events. The new audit re-read the official answers and reconstructed all 966 positive active account-days. A positive requires a keyed event by the named insider on their own account. Other-account observations still count as activity. Dates and keys are unique and ordered. No identity, answer, scenario or department is a predictor. We regenerated pre-test matrices without scenario or 2011 rows, checked exact equality, and verified that every training row belongs to exactly one shard and departments stay intact. This does not independently rescan all raw events when the caches exist.

* Training through October 2010 has 209,182 rows and 565 positives. November–December validation has 37,241 and 157. The 2011 evaluation has 84,029 and 244. No class resampling. Class weights adjust the training loss only. Balanced accuracy is the mean of sensitivity and specificity.
* No completely untouched outcome window remains. The first study and contributor analyses already examined CERT r4.2. The new protocol fixes ten previously unused department seeds and a February-onward sensitivity slice before fitting. That slice retains January history and shares observations with the primary test. It checks temporal sensitivity, without providing independent replication.
* Train accounts can recur. December 2009 LDAP departments are shuffled as whole groups using each seed, then assigned round robin to five sites using training users. Missing departments use UNKNOWN. Five worker threads receive only local training arrays. The trusted preparation harness computes pooled training moments and holds validation data. No claim of fully decentralized preprocessing.
* Current 16 counts are file, HTTP, device, logon and email events, five corresponding outside-hour counts (before 07:00 or from 19:00), Logon, Logoff, Connect, Disconnect, mail bytes and attachments. Apply log1p and standardize on training rows only. Core appends current log deviations from prior account means and prior seven-active-day mean logs. No future events. History carries across windows. Decisions are available after day end.
* The predefined compact subset drops Logoff and Disconnect and retains the other 14 current and 14 deviation features, 10 contributor descriptors and 12 activity contrasts. Metadata adds 44 fields to core. These are EXE, document and ZIP counts, PC count, external mail attachments, jobs, competitor and cloud HTTP counts, first logon and last logoff hours plus USB connects, and three transformations (current minus prior mean, recent seven-day mean, recent minus prior mean). Rich adds 24 contrasts for 14-active-day and older activity, including activity indicators. See [exact columns](../../src/paper/study.py) and [history construction](../../src/security/target.py). We excluded other-PC counts based on a full-period primary PC. The feature groups are fixed by design, with no supervised ranking on pooled employee rows.

## Fitting and selection

[Configuration](../../configs/paper.json) indexes candidates from zero. All tree fits use one XGBoost histogram thread per active worker, full sampling, binary logistic loss and base .5. Five clients make one tree each from the same ensemble in Bagging. Cyclic visits one client at a time in a seed-shuffled repeating order. Both 120-tree controls expose the learner to 24 full training passes in total, with different synchronization. Each Cyclic step uses .4. Bagging divides its nominal .4 by five. The centralized comparator uses .4 on pooled data for 120 steps, so it has more training-row exposure. It is an architectural control.

We evaluated 20 configurations on seeds 211 and 223, then repeated the three highest ranked nonbaseline configurations and baseline on all ten seeds. The original control fits are reused. Depth 3–6, nominal rates .35–.55, weight 1–20, minimum child weight and L2 penalty 1 or 2, tree count 90–150. The search is staged, not exhaustive. The earlier [validation sweep](../final/validation_sweep.csv) covers budgets through 600. Fixed checkpoint budgets prevent test-guided stopping. No adaptive per-client stopping. Unequal numbers of trees per client would change the aggregation protocol.

Raw probabilities are calibrated to .7 at the validation F1 optimum, piecewise linearly between 0 and 1. Risk is the larger of today's calibrated score and its causal per-account EWMA, weight .75 on today. Reset the smoother at validation and test start. Compare validation F1 and F2 cutoffs against maximum balanced accuracy subject to precision ≥85% and FPR ≤0.05%. Lowest threshold wins ties. Omit an infeasible constrained cutoff. Only complete seed sets enter ranking. The practical filter applies these precision and FPR limits **on average** and caps mean fit seconds, model bytes and payload at 125% of the baseline each. These are study choices, not production requirements. Rank practical candidates first by the average of balanced accuracy and F1, breaking ties by fit time. The unconstrained Pareto indicator considers that quality measure, time, RSS, model bytes and payload. Infeasible operating points can appear on the frontier.

The selection file was hashed before refits. Replay verifies the chosen checkpoint bytes for every method and seed. The selected implementation reuses immutable broadcast buffers and batches ordered binary one-tree merges into one JSON encoding per round. The search uses Flower's original merger. Equivalence is checked against its checkpoints and in regression tests. The paired comparison includes this implementation change. It cannot isolate the effect of tree count alone.

## Timing and statistical interpretation

Fit timings include matrix creation, local training, model exchange in memory, aggregation and export. They exclude preparation, checkpoint validation, test inference and TLS. In-memory payload counts serialized broadcasts and uploads, excluding the final distribution. Bagging uses JSON for exchange, Cyclic uses UBJ. Storage is UBJ for all. Batch inference is the median of five warm 84,029-row calls per seed. RSS is a 10 ms sample of the full process including loaded libraries and retained memory, with incremental peak also recorded. It is not an isolated model allocation.

Randomized serialized trials run on one shared Mac. A half-second precheck waits for ≤30% CPU usage. No concurrent project workloads were scheduled, but desktop services and allocator reuse remain timing confounders. Compare within harness. Do not infer WAN speeds or cloud resource requirements.

Statistics use ten seeds with identical test observations. We report sample SD, median, interpolated p95 and untruncated two-sided Student 95% intervals across seed means. Interval endpoints can exceed natural bounds. Differences use paired seeds. Two-sided exact sign-flip tests enumerate 1,024 signs under symmetric paired differences. Bonferroni correction covers all reported tests. These are exploratory checks of partition and timing variability. They cannot infer independent new-population uncertainty. The deterministic centralized predictions repeat across seeds. PR-AUC is trapezoidal and AP is average precision.

## Transport, policy and trust boundary

The [eight-arm driver](../../src/paper/security.py) maps display codes to the [frozen suite registry](../../configs/security/suites.json). Study S1 means registry S2, and study S2 means registry S4. The remaining encrypted arms use H1. See [the TLS validation notes](../team/VALIDATION.md).

| Arm | Key exchange / authentication | Lifecycle |
|---|---|---|
| S0 | Plain loopback control | Persistent |
| S1 | X25519 / ECDSA P-256 | Persistent |
| S2 | ML-KEM-768 / ML-DSA-65 | Persistent |
| A1 | X25519MLKEM768 / ML-DSA-65 | Fresh mutual TLS each round |
| A2, B1 | Same hybrid | Persistent |
| A3, B2 | Same hybrid | Initial mutual TLS, then verified TLS PSK resumption with fresh hybrid exchange |

All encrypted links use TLS 1.3 AES-256-GCM. The binding checks peer identity, chain, key type, cipher, group, version, reuse state and absence of early data on both peers. A ticket continues prior authentication. No composite authentication or new certificate signature on resumption is claimed. No 0-RTT uploads. The client and aggregator are trusted. External attackers and malicious employees are in scope. A compromised endpoint, malicious client, poisoning, inference by the server and production key management are outside this experiment. The server can read the updates.

Full FL time starts at client dispatch and includes matrix creation, local fitting, connections, final distribution and export. PKI and TLS contexts are provisioned beforehand. We check five delivered copies, a digest of every ordered upload and merged broadcast, serialized checkpoint bytes and test predictions. Server TLS handshake means exclude TCP setup. Server BIO bytes include framing and handshake records, excluding IP/TCP. Write and read millisecond counters sum thread CPU around both peers' SSL calls. They include library and socket work. Separate component samples use 30 trials per seed after warm-up, with AES and signature operations on the first tree. CPU utilization sums client and server CPU seconds divided by wall time times 100. It can exceed 100%. Peak RSS sums two processes sampled at 20 ms and may double-count shared pages.

A and B run identical L2 cryptography independently. No employee score selects a department's transport. E5 and E6 independently replay the same captured predictions under identical access rules. Because every transport recovers identical scores, L1 replays are shared across connection modes. Static allow-all is a separate enforcement control. Each completed day represents one synthetic 4 KiB access. Risk is rescaled so the locked cutoff maps to .7. The four tiers start at 0 (allow), .2 (monitor), .45 (step-up), .7 (deny, revoke, authenticate alert). Missing history fails closed. Behavioral flags can raise allow to monitor. Simulated approvals succeed, cached up to three days unless risk rises. Seven-day sessions can be revoked and simulated review reinstates before the next request. E5 uses AES-256-GCM session keys. E6 derives AES-256 keys via HKDF-SHA256 for tiers 2 and 3. Timers include risk updates and local enforcement, excluding inference, review, human MFA and endpoint networking. A malicious day denied is a proxy outcome. It does not demonstrate actual prevented data loss.

## Artifact details

The validation lock SHA-256 is `2e0b0e82edf1fb64b3924d4d0314825344b319aa52905a805b39f726613ad205`. We applied the fixed selection rules before scoring. The driver enforces acceptable data prefix shapes and locked probability transforms. Prior exposure to the chronological test cohort makes these findings retrospective. The new identifiers refer to partition seeds. The sensitivity analysis was defined in the configuration before the run.

The [compact implementation](../../src/paper/study.py) uses the exact indices of two feature families. The 12 history columns are the fast-minus-old and current-minus-old values for Connect, file, file off-hours, device off-hours, HTTP off-hours and Logon, with a 14-active-day window. The rich group adds the corresponding presence indicators as well. The component tests and replay labels describe synthetic events.

## Result directory

The [model CSV](models.csv) contains one full-window and one overlapping time slice per model and seed. The [transport CSV](transport.csv) holds one complete training measurement per seed and arm. [Access](access.csv) has one whole replay per seed and policy. [Components](components.csv) contains repeated primitive samples. [Client totals](clients.csv) contain only aggregate counts for simulated sites. The [summary](summary.csv) reports unscaled fractions, bytes, seconds and explicitly suffixed units. The precheck and host CPU fields record shared machine utilization. The p95 of ten seed means describes seed dispersion, whereas the p95_us column in access.csv describes requests within a seed.

The CSV display name Cyclic denotes FedXgbCyclic. S0 is confined to loopback. The recommended A2/A3 design uses the same employee policy as the B alternatives. All intermediate per-event checks, certificates and model files stay in ignored storage or ephemeral directories.

### Phase boundaries and verification

Use [the screen](screen.csv) for the first two assignments, [the frontier](frontier.csv) for the repeated candidates, [validation](validation.csv) for calibration and [learning](learning.csv) for checkpoint timing. The model study logged ten department partitions, four full evaluations each and a sensitivity slice. The sensitivity mask starts on 1 February 2011 and includes 168 malicious days. The [stopping replay](early_stopping.csv) and [Cyclic reruns](cyclic_sensitivity.csv) are validation-only diagnostics after the frozen test run. The transport time includes the aggregation integrity digest. Component ciphertext timing uses the cryptography library. Tests exercise real sockets on the loopback interface. All scripts must run from the checkout root with Python assertions enabled.

The original 120-tree Bagging implementation remains available through the default [trainer](../../src/validation/bench.py). The batch merger is opt-in. Security reuses the existing [experiment](../../src/security/experiment.py) and [employee workflow](../../src/team/service.py). The [configuration](../../configs/paper.json) controls the candidate order, folds, access weight and limits, with model decisions stored in the lock. [Threshold calculations](../../src/paper/study.py) train on validation outcomes only. A successful precheck does not exclude background activity.
