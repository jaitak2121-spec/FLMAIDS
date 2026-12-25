# FLMAIDS

## Paper study · parallel detection and secure model delivery

[Research report](docs/paper/REPORT.md) · [Reproduce](docs/paper/METHODS.md) · [Locked model](docs/paper/lock.json) · [18 figures](docs/paper/FIGURES.md) · [LaTeX tables](docs/paper/tables.tex) · [Statistics](docs/paper/summary.csv)

Five trusted departments train local XGBoost trees. The server merges their updates and returns a common model. Employee risk controls access separately from authenticated departmental transport.

| New ten-seed comparison | Balanced accuracy | Precision | Recall | F1 | Fit time | Model |
|---|---:|---:|---:|---:|---:|---:|
| Central XGBoost, 120 | 98.15% | 96.71% | 96.31% | 96.51% | 1.707 s | 165 kB |
| FedXgbCyclic, 120 | 91.96% | 69.06% | 84.10% | 75.12% | 2.535 s | 153 kB |
| FedXgbBagging, 120 | 94.81% | 84.93% | 89.67% | 86.75% | 1.508 s | 195 kB |
| Selected FedXgbBagging, 90 | 94.61% | 85.24% | 89.26% | 86.91% | 0.720 s | 146 kB |

**Use the 90-tree model when local training and frequent updates matter.** Its 18 parallel rounds cut mean fit time by 52% relative to the 120-tree Bagging control. The change in balanced accuracy was −0.20 percentage points. The centralized reference requires pooling. The efficient model fell short of the 97% balanced accuracy and 90% F1 research targets. These are day-end results on 84,029 naturally distributed CERT r4.2 test days. They do not establish superiority over published MAIDS agent-level scores.

Across [80 matched transport runs](docs/paper/transport.csv), every model and test prediction matched its locked reference. Persistent hybrid TLS used 10.19 MB per fit. Reconnecting every round with verified PSK used 11.43 MB. Employee replay averaged 217.8 malicious days denied, 40.6 false denials and 47.6 benign prompts under both encryption policies. [Security comparison](docs/paper/REPORT.md#6-static-and-risk-adaptive-hybrid-protection)

![FLMAIDS architecture](docs/paper/architecture.png)

Run `bash scripts/paper.sh --summarize` with the documented dependencies to rebuild the evidence from published CSVs. Use `--replay` with restricted local data for the frozen model or `--full` to repeat selection. Prior results below remain attributed to their own experiments.

[Employee decisions](docs/paper/access.csv) · [Verified handshakes and training](docs/paper/transport.csv) · [Original MAIDS comparison](docs/paper/REPORT.md#7-comparison-with-published-maids)

## Previous validation study · 120 and 900 trees

[Final comparison](FINAL_COMPARISON.md) · [Protocol and audit](docs/final/PROTOCOL.md) · [Speaking guide](docs/final/SPEAKING.md) · [Security statistics](docs/final/final_security_comparison.csv) · [Model statistics](docs/final/final_model_comparison.csv)

Use **persistent hybrid TLS between departments, PSK on reconnect and a separate employee risk gate**. In 70 new 120-tree FedXgbBagging trials on CERT r4.2, all seven transport arms delivered identical models and predictions within each of ten seeds. Both hybrid arms averaged 16.52 MB persistent and 18.20 MB with reconnects every round. All 2,300 requested resumptions succeeded without early data.

At the locked 120-tree gate, balanced accuracy was **95.55%**, precision **84.41%**, recall **91.15%** and F1 **87.14%**. The separate 900-tree blend reached 99.02% balanced accuracy on three archived seeds at substantially higher cost. All figures use naturally imbalanced account-days. The employee access replay is simulated.

[Execution](docs/final/execution.png) · [Traffic](docs/final/communication.png) · [Handshakes](docs/final/handshake.png) · [Validation budgets](docs/final/budget.png)

![Test metrics at locked cutoffs](docs/final/accuracy.png)

Run `bash scripts/final.sh --summarize` after installing dependencies to regenerate public statistics and graphs. Use [the final protocol](docs/final/PROTOCOL.md) for full reproduction. Earlier studies below use their own seeds, operating points and timing scopes.

## Earlier three-seed integration study

Can trusted departments learn from local activity and exchange model updates securely while keeping employee false alarms manageable? This branch integrates Krish's balanced evaluation and session work, Anurag's [PR 1](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) and the chronological FedXgbBagging experiments. The historical snapshots remain intact in [krish](krish/README.md) and [hybrid_krish](hybrid_krish/README.md).

[Report and figures](docs/team/REPORT.md) · [Balancing and reconciliation](docs/team/RECONCILIATION.md) · [All models](docs/team/MODELS.md) · [Security checks and limits](docs/team/VALIDATION.md) · [Seed results](docs/team/matched.csv) · [Statistics](docs/team/statistics.csv) · [LaTeX](docs/team/paper.tex)

**L2** uses five parallel department clients, ordered server aggregation and bidirectional hybrid TLS 1.3. Prefer persistent X25519 + ML-KEM-768 with mutual ML-DSA-65 authentication and AES-256-GCM. Use PSK resumption on reconnects. The 120-tree runs averaged 16.03 MB persistent, 17.71 MB resumed and 19.66 MB with fresh full handshakes. All three delivered identical predictions. The trusted server sees updates.

**L1** uses separate employee EWMA risk and simulated four-tier enforcement. Start with fixed AES-256-GCM and adaptive access (E5). E6's additional key derivation produced identical decisions. Reduced challenges partly reflect less aggressive enforcement of low-risk behavioral flags. No production identity or MFA outcomes were tested.

The [common configuration](configs/team.json) uses CERT r4.2 active account-days, 48 core features, training through October 2010, November–December validation and 84,029 naturally distributed 2011 test days (244 malicious), seeds 17, 29 and 43. Balanced accuracy weights recall and specificity equally. No resampling. At Krish's benign validation 97th percentile, bagging recorded 98.47% balanced accuracy with 8.70% precision. At the validation F1 cutoff it recorded 93.98% balanced accuracy and 90.84% precision. The higher-budget 900-tree blend took 19.69 s and 135.65 MB over persistent hybrid TLS. Its locked F2 access rule achieved 99.02% balanced accuracy and 92.93% F1 on these three previously studied seeds. These results are single-host research measurements.

![Connection strategy](docs/team/connections.png)

### Contributors and result provenance

- [Jai Tak](https://github.com/jaitak2121-spec) coordinated the [unified comparison](docs/team/REPORT.md), including the chronological benchmark, hybrid transport experiments and access-policy evaluation.
- Krish contributed the [balanced evaluation and four-tier workflow](krish/README.md) and [hybrid session prototype](hybrid_krish/README.md).
- [Anurag’s PR #1](https://github.com/jaitak2121-spec/FLMAIDS/pull/1) introduced the shared FL and AEE implementation. The [reconciliation report](docs/team/RECONCILIATION.md) identifies code shared across the contributor snapshots.

For the original submissions, use the archived tables in the contributor folders. For the matched reruns, use [the per-seed measurements](docs/team/models.csv) and [verified TLS results](docs/team/transport.csv).

### Reproduce the integration study

Use a disposable checkout on Apple silicon with Xcode command-line tools, Homebrew, uv and a local TLS socket allowance. Obtain the [CERT archives](https://www.sei.cmu.edu/library/insider-threat-test-dataset/) under their terms. Put r4.2.tar.bz2 in Downloads and answers.tar.bz2 in data/raw. Allow over 20 GB for reconstruction. Never publish raw data, models, individual results or keys.

~~~bash
brew install libomp openssl@3 cmake ntl
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt -r configs/security/requirements.txt
uv pip check
mkdir -p results/team/published
mv docs/team/*.csv results/team/published/
bash scripts/team.sh
~~~

The [entry point](scripts/team.sh) runs tests, original controls, matched models, real socket experiments, policy replays, component trials and reporting. Use a fresh checkout for each changed configuration because private checkpoint filenames enable resuming. Do not disable assertions. To regenerate just the tables and figures from published CSVs in a clean checkout, run **python -m src.team.report** after installing dependencies. Earlier protocols below record different splits, budgets and timing scopes.

<details>
<summary>Historical studies and earlier reproduction commands</summary>


## Phase 2 — Quantum-Resistant Security Evaluation

**FedXgbBagging remains the training algorithm in every transport comparison.** Five clients train one tree apiece from the same ensemble. A trusted server authenticates the clients, reads their updates and appends the trees in site order. Encryption protects updates in transit. The server sees their contents.

[Speaking guide](docs/security/SPEAKING.md) · [Research results](docs/security/REPORT.md) · [All 16 figures](docs/security/FIGURES.md) · [Threat model](docs/security/THREATS.md) · [PR 1 review](docs/security/REVIEW.md) · [Reproduce](docs/security/REPRODUCE.md)

### Follow-up on balanced accuracy

The [six-model FedXgbBagging + AEE study](docs/security/TARGET.md) reached **98.72% mean balanced accuracy, 86.01% precision and 91.07% F1** across ten department partitions. Five of ten seeds met all three targets. This 900-tree blend has a higher budget than the 120-tree transport benchmark below. Precision varied substantially across partitions.

### Findings

[Balanced 1:1 check and teammate threshold comparison](docs/security/REVIEW.md#balanced-test-on-our-chronological-models) confirm 95.36% balanced accuracy for the original bagging cutoff. The PR risk score at 97% validation specificity reaches 98.37% balanced accuracy with 8.33% precision on the full test set.

Ten paired seeds, five department clients, 24 rounds, 120 trees, two processes on one Apple M2. All configurations reproduced the same test predictions. Mean accuracy **99.9167%**, balanced accuracy **95.36%**, recall **90.78%**, F1 **86.68%**. Always benign scores 99.710% accuracy with zero recall. Training time includes model transfer and final redistribution. The table gives mean seconds and decimal MB per persistent fit.

| Profile | TLS 1.3 exchange and authentication | Record cipher | Seconds | MB |
|---|---|---|---:|---:|
| S0 | Laboratory plaintext | None | 1.594 | 16.332 |
| S1 | X25519, ECDSA | AES-128-GCM | 1.865 | 16.370 |
| S2 | X25519, ECDSA | AES-256-GCM | 1.551 | 16.370 |
| S3 | X25519, ECDSA | ChaCha20-Poly1305 | 1.610 | 16.370 |
| S4 | ML-KEM-768, ML-DSA-65 | AES-256-GCM | 1.579 | 16.516 |
| S5 | ML-KEM-1024, ML-DSA-87 | AES-256-GCM | 1.615 | 16.572 |
| S6 | X25519 + ML-KEM-768, ECDSA | AES-256-GCM | 1.585 | 16.381 |
| H1 | X25519 + ML-KEM-768, ML-DSA-65 | AES-256-GCM | 1.619 | 16.516 |
| H2 | P-384 + ML-KEM-1024, ML-DSA-87 | AES-256-GCM | 1.768 | 16.573 |
| HA | Historical site risk selects H1 or H2 | AES-256-GCM | 1.663 | 16.536 |

![Training times including connection setup](docs/security/figures/seconds.png)

**Recommendation.** Use H1 for research requiring both hybrid exchange and post-quantum authentication. S4 recorded the lowest mean among fully PQ-authenticated options. S6 costs fewer bytes and retains classical authentication. The paired H1 minus S2 time difference was +.067 s with a 95% interval from −.026 to +.161 s. The experiment does not establish a general speed winner. HQC-192 and SLH-DSA were evaluated separately as components. [Aggregate statistics](docs/security/summary.csv) · [Paired differences](docs/security/effects.csv) · [Per-seed runs](docs/security/training.csv)

~~~mermaid
flowchart TD
  A[CERT r4.2 chronological features] --> B[Local department shards]
  B --> C[Concurrent FedXgbBagging clients]
  C -->|Selected profile, local trees| D[Trusted aggregation server]
  D -->|Same profile, global ensemble| C
  D --> E[Delivered model and validation cutoff]
  E --> F[Day-end detection]
  F --> G[Agent eligibility and causal EWMA]
  G --> H{Simulated cloud access}
  H --> I[Allow or monitor]
  H --> J[Step-up requires simulated approval]
  H --> K[Deny, revoke and record local alert]
~~~

### Roadmap

1. **FL comparison** completed for the common simulated benchmark.
2. **FedXgbBagging selection** completed for parallel local training.
3. **Six security configurations** implemented and evaluated on loopback, plus S0 and three hybrid extensions.
4. **Eligibility and EWMA** measured with behavioral proxies. Authoritative entitlement data remain absent.
5. **Adaptive encryption and access** tested in simulation. Real MFA and operational alert delivery remain open.
6. **Integrated evaluation** verified on one host. Independent organizations, external validation and production authorization remain open.

Validation selected EWMA α=.50. The revised policy denied 91.31% of simulated malicious days and produced 1,611 unnecessary step-up prompts per test period. Human verification time was excluded. Keep this policy experimental.

### Running the benchmark

Use Python 3.11.15 and Homebrew OpenSSL 3.6.5 on Apple silicon. The [runbook](docs/security/REPRODUCE.md) covers the remaining prerequisites, frozen predictions, exact PR export, separate comparisons and full rerun commands. With the reference data and pinned environment ready, a short check is

~~~bash
uv pip install -r requirements.txt -r configs/security/requirements.txt
bash scripts/build_security.sh
python -m src.security.smoke
python -m src.security.experiment --profiles S0 S4 S6 H1 --seeds 17 --tag quick
~~~

## Previous validation study


Can organizations detect malicious activity without pooling raw records for training? We compared six models, verified prior claims from saved models and tested what happens when a detector drives an access decision. This branch evaluates a single-host simulation. It preserves the earlier experiments below.

[Supervisor brief](docs/validation/SUPERVISOR.md) · [Research report](docs/validation/REPORT.md) · [All figures](docs/validation/FIGURES.md) · [Reproduce](docs/validation/REPRODUCE.md) · [Paper draft](docs/validation/PAPER.md)

## Accuracy and execution time

Five paired seeds on the same 84,029 future active account-days. Federated models use five department groups. Times cover fitting and model handling on one Apple M2. Whiskers show sample SD. Centralized rows use the union of local training records.

![Five-seed mean accuracy and elapsed time](docs/validation/figures/supervisor.png)

| Method | Accuracy (%) | Training (s) | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|
| Centralized XGBoost | 99.980 | 1.693 | .967 | .963 | .965 |
| Centralized MLP | 99.094 | .748 | .253 | .732 | .354 |
| FedAvg | 94.947 | .643 | .043 | .672 | .079 |
| FedProx | 94.715 | .902 | .038 | .613 | .070 |
| FedXgbCyclic | 99.914 | 2.477 | .816 | .932 | .865 |
| FedXgbBagging | 99.936 | 1.474 | .900 | .884 | .889 |

**Decision.** Advance bagging for parallel training. Cyclic caught more malicious days in the five-seed run but averaged 56 false alarms versus 25. Across ten seeds bagging and cyclic reached 99.917% and 99.914% with F1 of .867 and .862. Their small detection gap is uncertain. Always predicting benign already gives 99.710% accuracy and catches zero threats.

**Cost.** Five concurrent bagging workers took 1.474 s versus 2.994 s sequentially. The five-thread pooled control took 1.656 s. Each local tree sees only one shard, so equal tree counts give the pooled model five times the row exposures. Centralized XGBoost achieved the best accuracy. These results cannot establish superiority over the [published MAIDS study](docs/validation/MAIDS.md), which used an extended three-class task and gives no matching elapsed time.

[Per-seed measurements](docs/validation/primary/runs.csv) · [Means, SD and intervals](docs/validation/summary.csv) · [Accuracy versus time](docs/validation/figures/pareto.png) · [Timing boundaries](docs/validation/SPEED.md)

## Architecture and status

~~~mermaid
flowchart TD
  A[CERT logs and separate answer key] --> B[Offline simulator and chronological split]
  B --> C[Site activity counts and prior account history]
  C --> D[Training-only moments and 48 features]
  D --> E[Pooled XGBoost or MLP reference]
  D --> F[Local MLP updates]
  D --> G[Concurrent local trees]
  D --> H[Sequential booster handoff]
  F --> I[FedAvg or FedProx weighted mean]
  G --> J[FedXgbBagging server append]
  H --> K[FedXgbCyclic]
  I --> L[Validation cutoff and frozen checkpoint]
  J --> L
  K --> L
  E --> L
  L --> M[Day-end detection and held-out evaluation]
  M --> N[Tree models plus eligibility proxy]
  N --> O{Simulated decision}
  O -->|Allow| P[Authenticated encryption of demo record]
  O -->|Deny| Q[Withhold record]
  L -. Separate test .-> R[Loopback mTLS and hybrid key exchange]
  R -. Future .-> S[Independent site deployment]
~~~

**Implemented and measured.** Same-account malicious observables define 966 positive days among 330,452 active days. Use 16 daily activity features and 32 causal history features. Train through October 2010, validate through December, then score January–May 2011. Thresholds maximize validation F1. Trees use 120 depth-five updates. MLPs use ten passes. Seeds 17, 29, 43, 59 and 71 drive the main analysis. [Audit](docs/validation/AUDIT.md) · [Statistics](docs/validation/STATS.md) · [Team protocol comparison](docs/validation/RECONCILIATION.md)

**Scale.** At 3, 5, 7, 10 and 20 department clients, bagging F1 averaged .897, .889, .747, .663 and .585. More clients meant fewer local passes and sometimes no local positives. [Client results](docs/validation/figures/scale.png) · [Site counts](docs/validation/scale/clients.csv)

**Integration.** The [Agent Eligibility Estimation prototype](docs/validation/AEE.md) uses proxy evidence. With automatic blocking, bagging falsely denies 1.89% of benign days. Keep it in simulation. The [seven-site adaptive encryption experiment](docs/daily/org_aee/README.md) answers a different question. [Security tests](docs/validation/SECURITY.md) cover local authenticated payloads, TLS 1.3 and hybrid key exchange. Real authorization logs, isolated hosts, secure aggregation and an independent holdout remain open.

**Research contribution.** A reproducible comparison of detection, elapsed time and the cost of local training, including negative policy results. [Prior work](docs/validation/RELATED.md) · [Limitations](docs/validation/LIMITATIONS.md)

The owner was assigned FedAvg and cyclic, the teammate FedProx and bagging. The benchmark independently implements both assignments. Historical FedTree, FedNova, FedYogi, autoencoder and [parallel controls](docs/daily/parallel/README.md) remain separate. To rerun, follow the [environment and commands](docs/validation/REPRODUCE.md).

<details>
<summary>Historical README and original budgets, results and status at cbe1621</summary>

## Prior project overview

Can sites keep activity records local during training and still detect malicious behavior with a manageable number of false alarms? FLMAIDS evaluates this question with two centralized classifiers and four federated methods on CMU CERT r4.2. The current prototype scores **one active account at the end of one day**. Connecting these scores to malicious-agent detection in MAIDS remains future work.

[Six-model report](docs/daily/primary/README.md) · [FL + AEE & Allow/Deny report](docs/aee/README.md) · [Results CSV](docs/daily/primary/results.csv) · [Protocol](docs/DAILY_PROTOCOL.md) · [Run instructions](#run-the-user-day-benchmark) · [Extended research](#extended-research-experiments) · [Earlier user-level study](#earlier-user-level-study)

## Research workflow,

A centralized MAIDS-style classifier needs pooled training data. Collecting records across sites creates a shared storage and governance burden. The FLMAIDS objective is to preserve local storage while achieving strong detection. In this simulation a trusted process prepares all shards and evaluates the models. During federated fitting each client loads its assigned shard. This tests training behavior on one machine. Production isolation and privacy remain open.

```mermaid
flowchart TD
    A["CERT r4.2 dataset"] --> B["Data preprocessing"] --> C["Feature set and labels"] --> D["Train / validation / test split"]
    D --> E["Centralized ML<br/>XGBoost and PyTorch MLP"]
    D --> F["Federated MLP<br/>FedAvg and FedProx"]
    D --> G["Federated XGBoost<br/>FedXgbCyclic and FedXgbBagging"]
    E --> H["Common test evaluation"]
    F --> H
    G --> H
    H --> I["Model comparison"]
    I --> J["Suitable detection model selection<br/>Shortlist only"]
    J --> K["MAIDS integration<br/>AEE + detection"]
    K --> L["Access control<br/>Allow / deny"]
    L --> M["Security implementation"]
    M --> N["Final testing and evaluation"]
    classDef complete fill:#ddf5ec,stroke:#197456,color:#123c30
    classDef review fill:#fff0c2,stroke:#af7600,color:#543800
    classDef pending fill:#eef1f7,stroke:#66778b,color:#182838
    class A,B,C,D,E,F,G,H,I,K,L complete
    class J review
    class M,N pending
```

**Completed** (green) through common evaluation, comparison, [FL + AEE integration and Allow/Step-Up/Deny access control](docs/aee/README.md) (`flmaids/`). **In review** (amber) is shortlist model selection. **Pending** (gray) are transport/post-quantum security layer implementation and final distributed evaluation. See the [FL + AEE technical guide](docs/aee/IMPLEMENTATION.md) and [security research plan](src/security/README.md).

## Approaches and original assignments

| Approach | Shared reference | Repository owner's assignment | Teammate's assignment |
|---|---|---|---|
| Centralized ML | XGBoost and PyTorch MLP | — | — |
| Federated MLP | PyTorch MLP | FedAvg | FedProx |
| Federated XGBoost | XGBoost | FedXgbCyclic | FedXgbBagging |

This repository independently implements both sets of assignments using [Flower strategies and local training](src/unified/learning.py), [model helpers](src/models/train.py) and a [common runner](src/unified/run.py). No independently developed teammate code or scores were imported. The [earlier three-model figure](docs/daily/assigned/README.md) covers the owner's assigned methods and pooled XGBoost.

## Data and experimental configuration

The [extractor](src/unified/daily.py) aggregates 32,770,222 events from 1,000 accounts into 330,452 active user-days, 966 positive. One or more official malicious event IDs attributed to the same account on that date defines a positive. Other days of an insider remain negative. Fifty cross-account events are excluded from positive attribution. Inactive days are omitted.

Each of file, HTTP, logon, device and email contributes a daily total and a count outside 07:00–19:00 (07:00 included in working hours, 19:00 excluded). Separate Logon, Logoff, Connect and Disconnect counts plus total email size and attachments complete the 16 inputs. Apply log1p, then standardize using training statistics. No identity, department, scenario, future activity or incident label enters the features.

| Window | Inclusive dates | Active days | Positives | Prevalence |
|---|---|---:|---:|---:|
| Training | 2 Jan–31 Oct 2010 | 209,182 | 565 | 0.2701% |
| Validation | 1 Nov–31 Dec 2010 | 37,241 | 157 | 0.4216% |
| Test | 1 Jan–17 May 2011 | 84,029 | 244 | 0.2904% |

- **Assignments.** Seeds 17, 29 and 43 shuffle whole users (approximate IID) or whole December 2009 LDAP departments (non-IID) round-robin across five clients. Missing departments form one group. All methods share test observations. Employees and campaigns can recur across windows.
- **Trees.** Each fit uses 40 depth-3 trees with unweighted logistic loss, testing rates 0.1 and 0.2. Centralized XGBoost uses all training rows per step. FedXgbCyclic visits one client per round for eight rotations. FedXgbBagging adds five local trees per round for eight rounds, dividing the nominal rate by five. Equal tree counts leave different row exposure and synchronization costs.
- **MLPs.** Hidden layers of 32 and 16 ReLU units, SGD, batch size 1,024 and rates 0.01 and 0.05. Positive loss weight is the square root of training negatives divided by positives. Central training runs ten epochs. FedAvg averages by sample count over ten rounds with one local epoch at all sites. FedProx adds a squared distance penalty from the incoming weights with μ = 0.1.
- **Selection.** Take the rate with highest final validation average precision (first listed on ties), then the lowest threshold maximizing validation F1. Lock both before testing. Each selected model uses its own cutoff, including for scenario recall. See [configuration](docs/daily/primary/configuration.json) and [per-seed thresholds](docs/daily/primary/seeds.csv).

## Six-model test results

### IID versus department non-IID

Mean ± sample SD across seeds 17, 29 and 43. Both assignments use the same 84,029 test days. The two centralized models train on pooled data, so their reference scores repeat across assignments.

| Model | IID F1 | Department F1 | IID PR-AUC | Department PR-AUC |
|---|---:|---:|---:|---:|
| Centralized XGBoost | 0.439 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 | 0.561 ± 0.000 |
| Centralized MLP | 0.114 ± 0.004 | 0.114 ± 0.004 | 0.055 ± 0.002 | 0.055 ± 0.002 |
| FedAvg | 0.050 ± 0.006 | 0.075 ± 0.013 | 0.026 ± 0.005 | 0.033 ± 0.007 |
| FedProx | 0.049 ± 0.009 | 0.076 ± 0.037 | 0.025 ± 0.005 | 0.035 ± 0.014 |
| FedXgbCyclic | 0.255 ± 0.067 | 0.462 ± 0.172 | 0.194 ± 0.045 | 0.390 ± 0.223 |
| FedXgbBagging | 0.147 ± 0.041 | 0.163 ± 0.157 | 0.065 ± 0.035 | 0.120 ± 0.134 |

FedXgbCyclic led the four primary federated methods on mean F1 and PR-AUC under both assignments. Its department F1 ranged from 0.268 to 0.594. Centralized XGBoost had the highest mean PR-AUC overall.

### Complete results

Mean ± sample SD over three seeds. Each pooled reference appears once and applies to both client distributions. FPR is a fraction. Time is measured in seconds for the selected fit, excluding validation and scoring. File size is measured in bytes. Payload is the counted Flower array bytes sent and received, an estimate of communication that omits network overhead. Zero means no federated exchanges. Central data collection is unmeasured.

| Method | Clients | Accuracy | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR | Train s | Payload B | File B |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XGBoost | Pooled | 0.9974 ± 0.0000 | 0.594 ± 0.000 | 0.348 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 | 0.982 ± 0.000 | 0.00069 ± 0.00000 | 5.327 ± 0.415 | 0 ± 0 | 45567 ± 0 |
| MLP | Pooled | 0.9692 ± 0.0047 | 0.062 ± 0.002 | 0.683 ± 0.115 | 0.114 ± 0.004 | 0.055 ± 0.002 | 0.941 ± 0.002 | 0.02995 ± 0.00508 | 0.632 ± 0.075 | 0 ± 0 | 7037 ± 0 |
| FedAvg | IID | 0.9403 ± 0.0329 | 0.027 ± 0.002 | 0.571 ± 0.352 | 0.050 ± 0.006 | 0.026 ± 0.005 | 0.914 ± 0.013 | 0.05860 ± 0.03406 | 0.698 ± 0.043 | 516600 ± 0 | 7037 ± 0 |
| FedAvg | Department non-IID | 0.9637 ± 0.0241 | 0.043 ± 0.008 | 0.495 ± 0.295 | 0.075 ± 0.013 | 0.033 ± 0.007 | 0.924 ± 0.012 | 0.03494 ± 0.02498 | 0.704 ± 0.063 | 516600 ± 0 | 7037 ± 0 |
| FedProx | IID | 0.9420 ± 0.0330 | 0.026 ± 0.004 | 0.552 ± 0.367 | 0.049 ± 0.009 | 0.025 ± 0.005 | 0.912 ± 0.014 | 0.05690 ± 0.03419 | 1.008 ± 0.137 | 516600 ± 0 | 7037 ± 0 |
| FedProx | Department non-IID | 0.9684 ± 0.0279 | 0.048 ± 0.032 | 0.363 ± 0.268 | 0.076 ± 0.037 | 0.035 ± 0.014 | 0.902 ± 0.023 | 0.02980 ± 0.02872 | 1.002 ± 0.084 | 516600 ± 0 | 7037 ± 0 |
| FedXgbCyclic | IID | 0.9954 ± 0.0008 | 0.252 ± 0.016 | 0.287 ± 0.137 | 0.255 ± 0.067 | 0.194 ± 0.045 | 0.970 ± 0.008 | 0.00253 ± 0.00124 | 1.316 ± 0.093 | 1746661 ± 52257 | 43591 ± 947 |
| FedXgbCyclic | Department non-IID | 0.9976 ± 0.0005 | 0.673 ± 0.215 | 0.374 ± 0.193 | 0.462 ± 0.172 | 0.390 ± 0.223 | 0.970 ± 0.023 | 0.00056 ± 0.00045 | 1.196 ± 0.036 | 1658895 ± 98699 | 40905 ± 2443 |
| FedXgbBagging | IID | 0.9922 ± 0.0038 | 0.152 ± 0.114 | 0.210 ± 0.074 | 0.147 ± 0.041 | 0.065 ± 0.035 | 0.922 ± 0.003 | 0.00551 ± 0.00400 | 1.224 ± 0.084 | 746582 ± 46531 | 40017 ± 1422 |
| FedXgbBagging | Department non-IID | 0.9924 ± 0.0058 | 0.357 ± 0.524 | 0.157 ± 0.056 | 0.163 ± 0.157 | 0.120 ± 0.134 | 0.934 ± 0.025 | 0.00512 ± 0.00581 | 1.306 ± 0.153 | 695675 ± 52936 | 38675 ± 1905 |

## Six-model comparisons

### IID by user

![Six methods with random whole-user assignment](docs/daily/primary/iid.png)

### Department non-IID

![Six methods with whole-department assignment](docs/daily/primary/department.png)

**Figures 1–2.** Each curve averages three seeds at the union of observed recall or false-positive coordinates by piecewise linear interpolation, preserving vertical jumps. Legends show mean ± sample SD of full trapezoidal areas. ROC displays only the first 25% of the FPR range. Convergence averages logged validation average precision (AP) by communication round with horizontal final centralized references. A round represents different work for each method. Scenario bars show mean ± sample SD at the locked thresholds, with 16, 226 and 2 positive days respectively. Scenario 3 represents only one account.

## Findings and model selection

**Advance FedXgbCyclic to a larger validation study** when limiting false alarms matters and 40 sequential exchanges are feasible. Among the four primary federated methods it led mean F1 and PR-AUC under both assignments. Department clients averaged 47 false alarms and caught 91 of 244 positive days. Missing roughly 153 days limits its use for automatic access decisions.

Pooled XGBoost had higher department-comparison PR-AUC in every seed. Cyclic F1 exceeded its 0.439 in two seeds and fell to 0.268 in the third. The [paired analysis](docs/daily/analysis/README.md) shows substantial uncertainty. The three runs share a single test period. No statistical superiority or production scalability is established.

### FedXgbCyclic versus FedXgbBagging

Department non-IID results across the same three seeds. Payload counts model arrays in both directions per selected fit, in decimal MB. The simulation excludes network overhead.

| Metric | FedXgbCyclic | FedXgbBagging |
|---|---:|---:|
| F1 | 0.462 ± 0.172 | 0.163 ± 0.157 |
| PR-AUC | 0.390 ± 0.223 | 0.120 ± 0.134 |
| Precision | 0.673 ± 0.215 | 0.357 ± 0.524 |
| Recall | 0.374 ± 0.193 | 0.157 ± 0.056 |
| False alarms on 83,785 benign days | 47.0 ± 38.0 | 429.0 ± 486.7 |
| Payload (MB) | 1.659 ± 0.099 | 0.696 ± 0.053 |
| Communication rounds | 40 | 8 |
| Trees per round | 1 | 5 |
| Total trees | 40 | 40 |

Cyclic achieved higher F1 and PR-AUC in all six [matched seed and assignment comparisons](docs/daily/primary/README.md#cyclic-versus-bagged-boosting) and fewer false alarms in four. Bagging reduced mean department payload by **58.1%** and completed training in eight rounds. Each round involved all five clients, while cyclic visited one client at a time.

![Comparison of sequential and bagged boosting](docs/daily/primary/boosting.png)

### Implications for deployment

FedAvg and FedProx used the smallest payloads but averaged 2,927 and 2,497 false alarms. All four keep training updates local to assigned shards under the same simulation assumptions. Next, evaluate more time windows, seeds and client counts, measure real latency and dropouts, and agree on an acceptable missed-detection and false-alarm budget before selecting a model.

### Supporting figures

![F1 and PR-AUC under both assignments](docs/daily/primary/distribution.png)

![False alarms and rates](docs/daily/primary/false-positives.png)

| Detection | Federated cost |
|---|---|
| ![F1](docs/daily/primary/f1.png) | ![Communication](docs/daily/primary/communication.png) |
| ![PR-AUC](docs/daily/primary/pr-auc.png) | ![Training time](docs/daily/primary/time.png) |
| ![Precision and recall](docs/daily/primary/precision-recall.png) | ![Model size](docs/daily/primary/size.png) |

![Performance retained versus same-seed pooled models](docs/daily/primary/retention.png)

Whiskers are sample SD and can extend beyond the metric range. Retention is the mean of paired ratios to the corresponding centralized family. [All 12 figures in PNG, SVG and PDF](docs/daily/primary/README.md#figure-downloads).

## Run the user-day benchmark

For the primary comparison on Apple silicon, install Xcode command-line tools, Homebrew and uv. Obtain [CERT r4.2](https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247) under its terms and place the archive in Downloads. Use a fresh clone for a new experiment. From the project root on this branch run

```bash
brew install libomp
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt
uv pip check
mkdir -p data/raw results
export OMP_NUM_THREADS=1 MPLCONFIGDIR="$PWD/data/mpl" MPLBACKEND=Agg
curl -fLsS https://ndownloader.figshare.com/files/24857828 -o data/raw/answers.tar.bz2
python -m src.unified.daily "$HOME/Downloads/r4.2.tar.bz2"
python -m pytest -q tests/test_daily.py tests/test_diagnostics.py tests/test_primary.py
python -m src.unified.run --methods XGBoost MLP FedAvg FedProx FedXgbCyclic FedXgbBagging
python -m src.unified.primary
```

With all 30 selected runs already present in results/daily, activate the environment, set the exports above and run only `python -m src.unified.primary`. It reads the local scores and logs, verifies areas and scenario recall, and regenerates docs/daily/primary tables and figures. Local timings will vary. The public aggregates support table checks without private files. Exact curves require local predictions. The complete ten-method audit below additionally replays checkpoints.

## Extended Research Experiments

Horizontal FedTree, FedYogi, FedNova and the federated autoencoder extend the primary study. The original ten-method tables and figures follow for continuity. [Ten-method analysis](docs/daily/analysis/README.md) · [Research report](docs/daily/REPORT.md) · [Research log](RESEARCH_LOG.md)

**FedXgbCyclic had the highest mean federated F1 with department clients (0.462 ± 0.172). FedTree led with randomly assigned users (0.278 ± 0.051).** Under department assignment, cyclic boosting missed about 153 of 244 positive days on average. FedYogi caught more positives but generated about 5,645 false alarms against 47 for cyclic boosting. These are candidates for further research.

![Insider recall, F1 and PR-AUC by client assignment](docs/daily/figures/distribution.png)

### Test results

Five clients trained on 209,182 active days. November–December 2010 validation data selected the learning rate and F1 threshold. The shared test period from January to May 2011 contains 84,029 days, including 244 positives. The same employees may recur across time windows. This measures same-day detection, not advance warning.

Means ± sample SD use seeds 17, 29 and 43. IID denotes random assignment of whole users. Department denotes non-IID assignment of whole departments. Pooled results use all training rows.

| Method | Assignment | Recall | F1 | PR-AUC |
|---|---|---:|---:|---:|
| XGBoost | Pooled | 0.348 ± 0.000 | 0.439 ± 0.000 | 0.561 ± 0.000 |
| MLP | Pooled | 0.683 ± 0.115 | 0.114 ± 0.004 | 0.055 ± 0.002 |
| FedAvg | IID | 0.571 ± 0.352 | 0.050 ± 0.006 | 0.026 ± 0.005 |
| FedAvg | Department | 0.495 ± 0.295 | 0.075 ± 0.013 | 0.033 ± 0.007 |
| FedProx | IID | 0.552 ± 0.367 | 0.049 ± 0.009 | 0.025 ± 0.005 |
| FedProx | Department | 0.363 ± 0.268 | 0.076 ± 0.037 | 0.035 ± 0.014 |
| FedXgbBagging | IID | 0.210 ± 0.074 | 0.147 ± 0.041 | 0.065 ± 0.035 |
| FedXgbBagging | Department | 0.157 ± 0.056 | 0.163 ± 0.157 | 0.120 ± 0.134 |
| FedXgbCyclic | IID | 0.287 ± 0.137 | 0.255 ± 0.067 | 0.194 ± 0.045 |
| FedXgbCyclic | Department | 0.374 ± 0.193 | 0.462 ± 0.172 | 0.390 ± 0.223 |
| FedYogi | IID | 0.598 ± 0.171 | 0.085 ± 0.086 | 0.038 ± 0.037 |
| FedYogi | Department | 0.710 ± 0.024 | 0.066 ± 0.032 | 0.032 ± 0.020 |
| FedNova | IID | 0.572 ± 0.354 | 0.050 ± 0.006 | 0.026 ± 0.005 |
| FedNova | Department | 0.499 ± 0.270 | 0.065 ± 0.018 | 0.030 ± 0.007 |
| Federated autoencoder | IID | 0.454 ± 0.115 | 0.021 ± 0.001 | 0.008 ± 0.001 |
| Federated autoencoder | Department | 0.374 ± 0.006 | 0.019 ± 0.000 | 0.008 ± 0.000 |
| FedTree | IID | 0.255 ± 0.092 | 0.278 ± 0.051 | 0.312 ± 0.028 |
| FedTree | Department | 0.184 ± 0.050 | 0.253 ± 0.033 | 0.241 ± 0.052 |

[All metrics with SD](docs/daily/summary.csv) · [54 selected runs](docs/daily/runs.csv) · [Validation histories](docs/daily/validation.csv) · [Client counts](docs/daily/clients.csv)

### Figures

The full [figure guide](docs/daily/REPORT.md#figure-guide) explains interpolation, uncertainty and cost accounting. FedTree uses an in-memory communication estimate. Flower counts encoded model arrays. Neither measures network traffic.

<details>
<summary>Ranking and convergence</summary>

![Precision–recall curves](docs/daily/figures/precision-recall.png)

![ROC curves](docs/daily/figures/roc.png)

![Validation convergence](docs/daily/figures/validation.png)

</details>

<details>
<summary>Scenarios and errors</summary>

![Recall by scenario](docs/daily/figures/scenarios.png)

![Confusion counts](docs/daily/figures/confusion.png)

</details>

<details>
<summary>Communication, training time and model size</summary>

![Communication volume](docs/daily/figures/communication.png)

![Training time](docs/daily/figures/time.png)

![Saved model size](docs/daily/figures/size.png)

![F1 versus communication cost](docs/daily/figures/tradeoff.png)

</details>

### Reproduce all ten methods

From the project root on macOS arm64, install Apple command-line tools, Homebrew and uv. Obtain the original archive from [CMU](https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247) under its terms. Keep all native builds and input files local. Use a dedicated checkout for FedTree.

```bash
brew install libomp cmake gmp ntl
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt
mkdir -p data/raw results
curl -fLsS https://ndownloader.figshare.com/files/24857828 -o data/raw/answers.tar.bz2
bash scripts/build_daily.sh
python -m src.unified.daily "$HOME/Downloads/r4.2.tar.bz2"
python -m pytest -q tests/test_daily.py tests/test_diagnostics.py tests/test_primary.py
python -m src.unified.run
python -m src.unified.audit
MPLCONFIGDIR="$PWD/data/mpl" python -m src.unified.figures
```

The pinned CPU build requires the upstream FedTree checkout under data/FedTree. The daily extractor streams the original archive independently of the older user-level scan. The [configuration](configs/daily.json) defines the split and budgets. The runner resumes complete method/seed combinations. For a scratch run use `python -m src.unified.run --methods FedAvg --seeds 17 --root results/scratch`. Use a fresh folder after code changes. The audit and plotting commands expect the complete default run, write aggregate tables and 300 dpi PNGs to docs/daily, and keep editable SVGs in results/daily/vector. The audit loads only trusted locally generated checkpoints. Never commit data/ or results/.

## Earlier user-level study

A reproducible CPU benchmark for retrospective insider detection on CMU CERT r4.2. The research question is how much detection quality, model size and communication change when simulated sites train on separate user records. This is an academic prototype. It does not reproduce the proprietary details of an extended MAIDS dataset or establish deployment privacy.

[Setup](#local-setup) · [Run experiments](#experiments) · [Data audit](docs/DATA.md) · [Learning guide](LEARNING_GUIDE.md) · [Research log](RESEARCH_LOG.md) · [Security roadmap](src/security/README.md)

## Experimental results

**FedXgbCyclic had the highest mean insider F1 among the federated methods** on both approximately IID clients (0.826) and clients with unequal sizes and insider proportions (0.851). Centralized XGBoost reached 0.904. With skewed clients, FedAvg accuracy rose from 70% to 90% while insider recall fell from 81% to 26%.

The table averages 24 runs across eight configurations and three seeds (17, 29 and 43). For each seed, all methods used the same 800 training users and 200 held-out users. Each holdout had **14 insiders**, so one additional miss changes recall by 7.14 percentage points on that split. These results measure retrospective detection on CERT r4.2. They do not establish early warning performance.

| Model | Training data | Recall | F1 | PR-AUC | Precision | False positive rate | Accuracy |
|---|---|---:|---:|---:|---:|---:|---:|
| XGBoost | Centralized | 1.000 | 0.904 | 0.993 | 0.825 | 1.61% | 98.50% |
| MLP | Centralized | 0.810 | 0.591 | 0.635 | 0.466 | 6.99% | 92.17% |
| FedXgbCyclic | IID | 0.905 | 0.826 | 0.922 | 0.762 | 2.15% | 97.33% |
| FedXgbCyclic | Non-IID | 0.952 | 0.851 | 0.917 | 0.771 | 2.15% | 97.67% |
| FedAvg | IID | 0.810 | 0.273 | 0.337 | 0.165 | 30.82% | 70.00% |
| FedAvg | Non-IID | 0.262 | 0.147 | 0.263 | 0.102 | 5.20% | 90.00% |
| FedTree | IID | 0.405 | 0.503 | 0.638 | 0.675 | 1.61% | 94.33% |
| FedTree | Non-IID | 0.405 | 0.503 | 0.638 | 0.675 | 1.61% | 94.33% |

Recall, F1 and precision refer to the insider class at a fixed threshold of 0.5. PR-AUC integrates the precision–recall curve across thresholds. All tree models used 40 trees of maximum depth three. FedTree used unweighted logistic loss. See the [full report](docs/RESULTS.md) for unweighted XGBoost controls, runtime, model size and measurement limits.

### Effect of client distribution

![Mean insider recall, F1 and PR-AUC for five IID and non-IID clients](docs/figures/partition.png)

### Training over 20 Flower rounds

FedAvg updates all five clients in each round. FedXgbCyclic visits one client and adds two trees. The table reports the final round, even when an earlier round scored higher.

![Mean F1 and PR-AUC by round for FedAvg and FedXgbCyclic under both partition schemes](docs/figures/convergence.png)

<details>
<summary>Communication costs</summary>

FedXgbCyclic exchanged 0.787 MB per IID run and 0.748 MB per non-IID run on average. FedAvg exchanged 1.033 MB in each setting. Flower counts serialized model arrays in both directions. FedTree estimates in-memory histogram and tree transfers across 120 level exchanges. These figures exclude network overhead and use different accounting methods.

![Mean payload in decimal MB, distinguishing Flower array counts from FedTree memory estimates](docs/figures/communication.png)

</details>

### Precision–recall curves and confusion matrices

The dotted line marks the 7% insider prevalence. In each matrix, rows show actual labels and columns show predictions. Class 1 denotes an insider. The lower-left cell counts missed insiders.

<details>
<summary>Seed 17 · All eight configurations</summary>

![Precision–recall curves for seed 17](docs/figures/pr-17.png)

![Confusion matrices for the 200 held-out users in seed 17](docs/figures/confusion-17.png)

</details>

<details>
<summary>Seed 29 · All eight configurations</summary>

![Precision–recall curves for seed 29](docs/figures/pr-29.png)

![Confusion matrices for the 200 held-out users in seed 29](docs/figures/confusion-29.png)

</details>

<details>
<summary>Seed 43 · All eight configurations</summary>

![Precision–recall curves for seed 43](docs/figures/pr-43.png)

![Confusion matrices for the 200 held-out users in seed 43](docs/figures/confusion-43.png)

</details>

## Local setup

Tested on Apple Silicon, Python 3.11.15, uv, Apple Clang and Homebrew. The lock targets macOS arm64. Run commands from the repository root. Use a fresh checkout for a new experiment series.

```bash
brew install libomp
uv venv --python 3.11.15
source .venv/bin/activate
uv pip install -r requirements.txt
uv pip check
mkdir -p data/raw results
curl -fLsS https://ndownloader.figshare.com/files/24857828 -o data/raw/answers.tar.bz2
python -m src.preprocessing.scan "$HOME/Downloads/r4.2.tar.bz2"
python -m pytest -q
python -m src.run --smoke
python -m src.run
```

Obtain r4.2.tar.bz2 from [CMU](https://kilthub.cmu.edu/articles/dataset/Insider_Threat_Test_Dataset/12841247) under its terms. Supply its actual location above. The reader checks its MD5, decompresses in parallel and accumulates counts in memory. The raw archive stays where it is. Keep data/, results/, local documents and environment files outside source control.

The offline preparation stage produces training-only scaling, partitions and a shared user holdout. The central trainer reads the pooled partition. Flower strategies select clients and aggregate replies through an in-process message loop. Each client fit reads its assigned shard only. A separate evaluator scores the global model. Ray is installed with Flower simulation support but unused. This transport implements a minimal Grid interface and sets Flower 1.46 TaskIdentity explicitly. Recheck that internal dependency when upgrading.

## Experiments

```bash
python -m src.run --methods mlp --out results/central-mlp
python -m src.run --methods xgb --out results/central-xgb
python -m src.run --methods fedavg --out results/avg
python -m src.run --methods cyclic --out results/cyclic
python -m src.run --methods xgb cyclic --unweighted
brew install cmake gmp ntl
bash scripts/build_fedtree.sh
python -m src.federated.fedtree.run
MPLCONFIGDIR="$PWD/data/mpl" python -m src.evaluation.report
python -m src.run --out results/repeat
python scripts/verify_results.py
```

The report reads the complete default run in results/main and optionally fedtree.csv. It writes all.csv, means.csv, std.csv, three seed-specific pairs of precision–recall and confusion plots, plus convergence, partition and communication plots. The replay checker assumes the default five clients and 20 rounds. Individual runs write configurations, round histories and checkpoints. FedTree records run.conf, a native log, scores and final model. Its build instruments the ignored checkout. Use a fresh dedicated clone there.

Edit a copy of configs/default.json and pass `--config path.json --out results/new-study` to src.run. Use a positive number of rounds, at least two clients and a positive Dirichlet alpha. The FedTree runner takes a positional JSON path and writes to results/main. Avoid mixing configurations in one report. Default MLP widths are 32 and 16, batch 32, Adam learning rate .005, two local epochs and all clients per round. The classification threshold is .5 throughout.

## Research context and next work

[MAIDS](https://doi.org/10.1007/s10586-023-04263-9) describes agent evaluation and XGBoost prediction on an extended 10,000-agent, three-category dataset. Sections 7.3–7.5 describe request and history attributes, comparisons and parameter sweeps. The preprocessing discussion includes missing-value handling, one-hot encoding and min–max normalization. We lack the extension, complete construction rules and exact split. This study uses numeric event proxies, training-only normalization, two labels and histogram trees. It omits the unknown class, access-control decisions, job categories and prior leak history.

[McMahan et al.](https://arxiv.org/abs/1602.05629) motivate example-weighted local training. [Li et al.](https://arxiv.org/abs/1812.06127) introduce a proximal penalty for heterogeneous clients. [Beutel et al.](https://arxiv.org/abs/2007.14390) describe Flower's client and server abstractions. Implementation references include [Flower PyTorch](https://flower.ai/docs/framework/tutorial-quickstart-pytorch.html), [XGBoost examples](https://flower.ai/docs/examples/xgboost-comprehensive.html), [FedXgbCyclic](https://flower.ai/docs/framework/ref-api/flwr.serverapp.strategy.FedXgbCyclic.html), [PyTorch weighted BCE](https://docs.pytorch.org/docs/stable/generated/torch.nn.modules.loss.BCEWithLogitsLoss.html), [XGBoost](https://xgboost.readthedocs.io/en/stable/python/python_api.html) and [FedTree](https://github.com/Xtra-Computing/FedTree).

The independent daily pipeline above implements FedProx and bagging separately from this historical runner. Future work includes rolling time windows, a larger seed study and authenticated distributed execution. Thanks to the academic supervision and student research team, CMU CERT and the upstream authors. Third-party projects remain under their respective licenses.

</details>

</details>
