# Three methods under department skew

[300 dpi PNG](assigned_methods_comparison.png) · [Vector SVG](assigned_methods_comparison.svg) · [Vector PDF](assigned_methods_comparison.pdf) · [Per-seed metrics and summaries](assigned_methods_comparison.csv)

![Test precision–recall, ROC, validation convergence and scenario recall for XGBoost, FedAvg and FedXgbCyclic](assigned_methods_comparison.png)

**Figure 1. Department-based non-IID evaluation on CERT r4.2.** Each seed (17, 29, 43) receives equal weight on the same test days. The upper panels average the three empirical curves at the union of their recall or false-positive-rate coordinates, using linear interpolation between observed points and preserving vertical jumps. Legends give mean full-curve trapezoidal areas, including the ROC portion beyond the displayed 0–0.25 range. The lower left averages logged validation average precision (AP, a stepwise PR summary) at each recorded update. FedAvg has ten all-client communication rounds. Each of the 40 cyclic boosting steps is one single-client communication round. The dashed line is pooled XGBoost's mean final validation AP (0.634). The lower right averages per-seed recall at each model's validation-selected F1 threshold. Scenarios 1, 2 and 3 contribute 16, 226 and 2 positive days respectively. All methods caught one of the two scenario 3 days per seed, both drawn from one account.

The training logs retain AP only. Intermediate FedAvg weights and validation scores were not saved, so a trapezoidal validation series cannot be recovered for all methods. The upper-left panel uses the benchmark's trapezoidal test PR-AUC throughout. The CSV reports sample standard deviations across seeds. Variability reflects model and client assignment changes on a fixed time split.

## Configuration

| Period | Active user-days | Positive | Prevalence |
|---|---:|---:|---:|
| Train · 2 Jan–31 Oct 2010 | 209,182 | 565 | 0.2701% |
| Validation · 1 Nov–31 Dec 2010 | 37,241 | 157 | 0.4216% |
| Test · 1 Jan–17 May 2011 | 84,029 | 244 | 0.2904% |
| All | 330,452 | 966 | 0.2923% |

- One decision per active account at day close, using log-local dates. An official malicious event must match the named insider's account on that day. Employees may recur across windows.
- For file, HTTP, logon, device and email logs, count all events and those before 07:00 or at/after 19:00 separately. Add Logon, Logoff, Connect and Disconnect counts, total email size and attachment count. Transform these 16 features with log1p and standardize using training statistics. Identity and department are excluded.
- Shuffle whole December 2009 LDAP departments per seed and assign round-robin to five clients, grouping missing departments together. Centralized XGBoost uses their training union.
- Both XGBoost methods fit 40 depth-3 trees with unweighted logistic loss and rates 0.1 or 0.2. Centralized training uses the union at every step. Cyclic training visits one client per tree for eight rotations.
- FedAvg uses a 32–16 ReLU MLP, example-weighted averaging, one local epoch per round, SGD, batches of 1,024 and rates 0.01 or 0.05. Positive binary cross-entropy weight is the square root of the training negative-to-positive ratio.
- Choose the rate with highest final validation AP per method and seed, taking the first on ties. Select the lowest threshold maximizing validation F1 and flag scores at or above it. The CSV records the locked rates and thresholds. Zero centralized rounds means no federated exchanges.

Run `OMP_NUM_THREADS=1 python -m src.unified.assigned` from the repository root with local benchmark artifacts. The script verifies selected checkpoints against saved scores, thresholds, final validation logs, scenario recall and test areas before exporting. See the [protocol](../../DAILY_PROTOCOL.md) and [validation logs](../validation.csv).
