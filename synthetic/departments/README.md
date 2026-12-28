# Five independent synthetic FL clients

[Integrated demo](../../docs/application/README.md) · [Optimized results](../../results/15_application/README.md) · [Original benchmark and results](../../results/14_synthetic_clients/README.md) · [Generator](../../src/departments/generate.py) · [Training code](../../src/departments/benchmark.py)

These are new training datasets. No CERT records, L1 request rows, L2 messages, trained models or saved scores enter the generator. Each department has its own employees and independent draws. Shared modeling assumptions make the five populations comparable. They are illustrative workplace profiles, without empirical calibration.

| Local CSV | Staff | Weekend attendance | Incident starts per 1,000 eligible days | Behavioral assumptions |
|---|---:|---:|---:|---|
| [HR](HR.csv) | 48 | 2.5% | 2.6 | Frequent email and attachments, mostly office hours |
| [Finance](Finance.csv) | 72 | 6% | 3.0 | Heavy document use, 45% higher workload from the 26th |
| [IT](IT.csv) | 96 | 21% | 3.6 | More sessions, web traffic, device use and maintenance |
| [Operations](Operations.csv) | 165 | 48% | 2.3 | Shift work, weekend attendance and fewer emails |
| [Sales](Sales.csv) | 125 | 10% | 3.3 | High email volume and web use |

First 20 rows of each file — [HR](samples/HR.csv) · [Finance](samples/Finance.csv) · [IT](samples/IT.csv) · [Operations](samples/Operations.csv) · [Sales](samples/Sales.csv). These previews never enter training.

## How records and labels are generated

1. NumPy SeedSequence receives root seed `20260701` and the zero-based department position above. Three child streams generate attendance, hidden incidents and observed activity separately. Weekday attendance probability is 92%. Each row is an active employee-day in calendar year 2025. Absences have no rows.
2. On an eligible active day outside an existing campaign, draw a rare incident start using the table rate. A campaign lasts 1–4 active days with equal probability, truncated at year end. Its intent is sampled once from a department-specific mixture. This hidden state supplies ground truth before activity is generated. There is no post-generation balancing, label threshold on observed counts or required class quota.
3. Employee and daily lognormal multipliers perturb Poisson activity rates. Campaigns can increase document transfers, outgoing mail or administrative activity. Legitimate bulk work on 2.8% of benign days follows the same activity families with lower average intensity. Random intensity and counts create overlapping classes. There are no fixed malicious event markers. Binomial draws allocate off-hours activity. Device pairs and session pairs close within each day.
4. `PROFILES` in the generator specifies exact rates in the order staff, weekend attendance, files, web, USB mounts, sessions, mail, attachments per mail, off-hours share, incident starts and scenario probabilities.

## Data dictionary

| Columns | Meaning and use |
|---|---|
| `user`, `department` | Synthetic employee key and local data owner. Used for history or grouping only. |
| `date`, `timestamp` | Local date and day-end observation time (23:59:59). These are daily summaries, not event streams. |
| `file`, `http`, `device`, `logon`, `email` | Daily activity counts. Lowercase logon includes login and logout events. |
| Five matching `*_offhours` columns | Subcounts outside 07:00–19:00, simulated directly. |
| `Logon`, `Logoff`, `Connect`, `Disconnect` | Individual session and device event counts. Column case matters. |
| `mail_bytes`, `attachments` | Simulated total message bytes and number of attachments. |
| `scenario`, `label` | Evaluation fields excluded from inputs. Scenario 0 means benign, 1 unauthorized bulk copying, 2 unauthorized mail transfer, 3 misuse of privileged activity. Binary label is 1 for a campaign day. Scenario numbers are specific to this simulator. |

The benchmark uses 16 current-day log1p counts, their 16 deviations from strictly earlier employee means, and 16 means over up to seven preceding active days. First-day history uses zeros. Only the 16 numeric fields above are allowed into this transformation. History is local and causal across split boundaries. Employees may recur across windows. The task is detection at day end, without any claim to forecast the next day or generalize to unseen employees.

## Reproduce separately

From the repository root in a clean checkout with the existing environment, run the following commands. The generator replaces only these five synthetic CSVs. The benchmark and report write only to `results/14_synthetic_clients/`. Timings depend on hardware and load.

```sh
python -m src.departments.generate
OMP_NUM_THREADS=1 python -m src.departments.benchmark
python -m src.departments.report
python -m pytest -q tests/test_departments.py
```

Recorded versions include NumPy 2.4.6, pandas 3.1.2, XGBoost 3.2.0 and Flower 1.46.0.
