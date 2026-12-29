# FLMAIDS | Final verification and demonstration

[Release evidence](../18_release/README.md) · [Five departments](../../synthetic/departments/README.md) · [Paper supplement](../18_release/paper.pdf) · [Overleaf ZIP](../FLMAIDS-Overleaf.zip) · [Paper corrections](../../docs/application/CORRECTIONS.md) · [Full catalog](../DEMO.md)

## What to present

Use **FedXgbBagging** for the parallel application. **Bagging** is its short name in the figures. **Cyclic** means **FedXgbCyclic**, the serial comparator. A blend averages the predicted probabilities of several components. It is separate from how each component is trained.

- **FedXgbBagging** distributes one shared model per round. Five workers concurrently fit one new tree each on their own department. The coordinator appends all five deltas in a fixed order. The application trains two 120-tree components over 48 rounds total. Each department contributes 24 trees per component. The service returns both final models to every department.
- **FedXgbCyclic** visits a single worker per step. It extends the previous model before the next worker fits. The same 240 trees need 240 sequential visits. It scored slightly higher on F1 and recall. Bagging used less training time and payload in every matched pair. See the [paired intervals](../18_release/paired.csv).
- The [validation lock](../18_release/lock.json) specifies FedXgbBagging. The [application](../../src/application/system.py) reads that selection. All 21 [transport runs](../18_release/security.csv) and both fresh demo runs used it. The 900-tree CERT study is a separate six-component reference. Its 98.72% balanced accuracy and 91.07% F1 do not describe this dashboard. The earlier 99.10% threshold is retrospective.

## Directory tree

Paths start at the repository root. Entries marked local are excluded from Git. Other research remains in the [historical catalog](../DEMO.md).

```text
FLMAIDS/
├── README.md
├── requirements.txt                         pinned Python dependencies
├── synthetic/departments/
│   ├── README.md                            generation, labels, split and schema
│   ├── HR.csv, Finance.csv, IT.csv, Operations.csv, Sales.csv
│   └── samples/                             20 rows per department
├── data/                                    local CERT material
│   ├── raw/answers.tar.bz2                  official labels
│   ├── unified/proposal.parquet             active account-days
│   └── processed/features.json              historical account-level baseline
├── src/
│   ├── departments/generate.py              independent simulator
│   ├── unified/daily.py                     CERT employee-day extraction
│   ├── application/
│   │   ├── system.py, dashboard.html        entry point and dashboard template
│   │   ├── core.py, demo.py                 fitting, aggregation and client links
│   │   ├── release.py, release_controls.py  client study and comparators
│   │   ├── release_diagnostics.py           scenarios and validation prefixes
│   │   ├── cert_comparison.py               frozen 900-tree comparison
│   │   ├── recovery.py                      employee session gate
│   │   ├── validation_check.py              separate validation-only check
│   │   └── release_report.py, final_report.py, report.py
│   ├── security/                            tls.py, identity.py, policy.py, access.py
│   └── workloads/transport.py               authenticated connection setup
├── configs/security/suites.json             H1 hybrid profile
├── scripts/
│   ├── flmaids.sh                           launch demonstration
│   ├── build_security.sh, secure_tls.c      native OpenSSL binding
│   └── reproduce_release.sh, verify_release.py
├── results/
│   ├── README.md, DEMO.md                   current index and complete catalog
│   ├── security/pr-features.csv.gz          local CERT metadata
│   ├── local_demo/dashboard.html            local output of most recent demo
│   ├── 18_release/
│   │   ├── dashboard.html                   saved run, download and open locally
│   │   ├── cert.csv, detection.csv, controls.csv, replication.csv
│   │   ├── validation.csv, control_validation.csv, lock.json, control_lock.csv
│   │   ├── departments.csv, curves.csv, prefix.csv, scenarios.csv
│   │   ├── security.csv, recovery.csv, summary.csv, paired.csv
│   │   ├── comparison, curves, departments, histograms, security, recovery (.png and .pdf)
│   │   ├── principal.tex, comparators.tex, models.tex, security.tex, tables.tex
│   │   └── paper.tex, paper.pdf, manuscript.tex
│   ├── 19_verification/                     this guide and validation_only.csv
│   └── FLMAIDS-Overleaf.zip                 standalone supplement sources
├── docs/application/                        README.md, CORRECTIONS.md, AUDIT.md
├── docs/paper/REPORT.md                     research report and historical studies
├── tests/                                   application, modeling and security tests
└── krish/, hybrid_krish/, flmaids/           preserved contributor code
```

In a separate regeneration, all five full CSVs and all five 20-row samples matched the generator.

The supplied raw archive is external to Git at `~/Downloads/r4.2.tar.bz2` on the research machine. The [CERT audit](../../docs/DATA.md) identifies the source. The private archive and answer-key checksums match the extractor. The SHA-256 of the local daily file matches the [recorded configuration](../../docs/daily/primary/configuration.json). These checks confirm file identity. This audit did not rebuild the historical feature cache from raw logs.

## Demonstration in five steps

1. **Prepare a clean environment.** Tested on Apple Silicon macOS with Python 3.11.15, Xcode command line tools, Homebrew OpenSSL 3 with X25519MLKEM768 and ML-DSA-65 support, and libomp. From a new directory, with Git and Homebrew installed, run

   ```bash
   git clone --single-branch --branch review/integrated-demo https://github.com/jaitak2121-spec/FLMAIDS.git
   cd FLMAIDS
   brew install python@3.11 openssl@3 libomp
   python3.11 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   .venv/bin/python -m pip check
   ```

2. **Run the application.** From the root, run `bash scripts/flmaids.sh`. It builds the local TLS library, generates temporary identities, trains on five CSVs, verifies delivery and predictions against the locked reference and evaluates employee access. Allow localhost connections. No CERT file, external server or private key is needed.
3. **Check the terminal.** Expect HR 7,732, Finance 11,781, IT 16,705, Operations 31,813 and Sales 20,707 training days. Each component ends with five counts of 24. The final message confirms five clients, five full handshakes and 20 verified resumptions. This is a planned reconnect schedule with no early model data.
4. **Show the dashboard.** Open the printed file URL in a browser, or run `open results/local_demo/dashboard.html`. Inspect the 48-step replay, filter to HR and export the client CSV. Across all departments seed 17 produces 122 alerts, 87 true positives and 154 malicious days in 22,094 test days. HR alone has nine alerts and eight true positives. The dashboard is a post-run snapshot. It displays aggregates from this execution.
5. **Compare recovery.** Keep the original open. Run `bash scripts/flmaids.sh --simulate-review --dashboard results/local_demo/review.html` and open the new URL. Verify that detection counts stay fixed while denied days fall from 1,831 to 308. This second run simulates successful approvals. It does not contact an identity provider.

For release verification run `.venv/bin/python scripts/verify_release.py` and `.venv/bin/python -m pytest -q -rs tests`. To repeat the whole client experiment, use `bash scripts/reproduce_release.sh`. It writes a new isolated directory and copies the published CERT reference. Only use its optional `--with-cert` flag when the private data and feature caches are available.

## Verification record

A fresh local Git clone of commit `a65188d` used a new Python environment, 98 pinned packages installed from the local uv cache, no private data directory and no prebuilt project TLS library. Both workflows completed. This checks a fresh environment on the research host. It does not check online package availability, other operating systems or off-host deployment. The original clean checkout passed 136 tests. Including three additional audit tests, 139 passed and two historical integrations were skipped. Both passed separately with the local CERT cache and native FedTree build. Dependency deprecation warnings remain.

[Verification script](../../scripts/verify_release.py) recomputes confusion-derived metrics and checks 23 displayed rows across the two primary READMEs. From the saved release inputs it regenerated six PNG/PDF pairs, five LaTeX table files and two statistics CSVs in an isolated folder. All 19 files matched byte for byte on the original platform. Different font or rendering environments can change bytes. The ZIP contained 13 matching files. A separate Tectonic build of its paper.tex matched all five rendered pages at 120 dpi. The PDF is an experimental supplement. The live Overleaf manuscript was not edited.

| Final figure or table | Source records in results/18_release |
|---|---|
| comparison, histograms | cert.csv and detection.csv |
| curves | curves.csv, detection.csv, prefix.csv and scenarios.csv |
| departments | departments.csv |
| security, recovery | security.csv and recovery.csv |
| principal, comparators and combined models tables | cert.csv, detection.csv, controls.csv and replication.csv |
| security table and all tables | security.csv and recovery.csv plus the model tables |
| summary and paired intervals | Per-run records above, with results/17_review/detection.csv only for differences from the previous client study |

The dashboard is a separate verified seed-17 run. Its timings can differ from the three-seed transport study. Prior study figures and the conceptual architecture diagram retain their original provenance.

## Can detection improve?

A [validation-only check](validation_only.csv) explored whether an earlier high score supports a moderate score on the next active day. The [script](../../src/application/validation_check.py) trained the locked configurations on January–August only. It compared raw probability p with the larger of p and the geometric mean of p and the same account's immediately preceding validation score. The first observation uses zero prior evidence. Each rule selected its own F1 cutoff on September (11,223 days, 89 positive) and used it unchanged in October (11,661 days, 90 positive). Only validation windows were scored.

| October means, seeds 211 and 223 | Precision | Recall | Balanced accuracy | F1 |
|---|---:|---:|---:|---:|
| Bagging, raw | 76.43% | 49.44% | 74.65% | 58.48% |
| Bagging, prior support | 79.61% | 49.44% | 74.67% | 60.23% |
| Cyclic, raw | 76.82% | 49.44% | 74.66% | 59.86% |
| Cyclic, prior support | 77.00% | 50.00% | 74.94% | 60.36% |

Bagging averaged 3.5 fewer false alerts without catching additional malicious days on average. The F1 change was small and varied by seed. Both months previously informed configuration selection, so October is exploratory. No test scores, thresholds or deployment settings were changed. A new independent population would be needed to test a preselected rule. Similar legitimate bulk work and low incident prevalence still limit detectability. Run `.venv/bin/python -m src.application.validation_check` to print the eight aggregate rows.

## Recovery trade-off

A direct high-risk denial invalidates the session. Subsequent low risk alone cannot restore access. The sustained review workflow requires a low observation at least 24 hours after revocation and another at least 24 hours later. Higher risk restarts the low-risk period. Fresh, separate identity/MFA and administrator signatures cover the user, resource, revocation, time and nonce. Proofs expire after five minutes. Missing or invalid evidence leaves the hold in place. Restoration creates a new session key. Department TLS resumption cannot restore employee access.

Across three seeds, mean benign days blocked solely by a previous hold fell from **1,583.7 to 175.0** with successful sustained review. Malicious days receiving access rose from **42.7 to 45.7**. The one-low alternative averaged 105.7 benign carryovers and 46.0 malicious releases. These [outcomes](../18_release/recovery.csv) count days, not verified entitlements. The default requires proof and supplies none. Approval quality, durable revocation across restarts and real reviewer response times remain untested. Do not enable automatic recovery on this evidence.
