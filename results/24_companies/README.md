# Study 24 · Five independent employers

[Datasets and assumptions](../../synthetic/companies_v1/README.md) · [Experiment](../../src/companies/experiment.py) · [Vector chart](comparison.pdf) · [All means and sample SDs](summary.csv) · [Company results](sites.csv)

**Context helped on both draws. Grouping by employer alone gave inconsistent gains.** The strongest evidence comes from comparing the same test days with the same training budget. The old departmental dataset represents a different simulation.

| Company-local models | Accuracy | Balanced accuracy | Precision | Recall | F1 | True alerts | False alerts |
|---|---:|---:|---:|---:|---:|---:|---:|
| Counts and history |99.44%|77.45%|68.24%|55.11%|60.23%|97.0|48.4|
| With context |99.55%|82.30%|73.75%|64.77%|68.78%|114.0|41.4|
| Fresh draw, counts and history |99.43%|75.59%|71.76%|51.35%|59.35%|95.0|39.8|
| Fresh draw, with context |99.51%|81.42%|72.69%|63.03%|67.36%|116.6|44.4|

All entries are means across five training seeds at validation F1 cutoffs. Positive days total 176 of 22,947 in the primary test. First-day detections rose from 19.2 to 28.0 of 68 starts. The fresh simulation has 185 positive days. There, false alarms rose by 4.6, despite higher precision. F1 improved for each seed on both draws. The repeats share observations and do not measure uncertainty across real employers.

![Two simulated populations, mean with sample SD](comparison.png)

## What changed?

The company partition fits each client only on its own employee records. A diagnostic control randomly assigns complete users to five artificial clients with matching headcounts (seed 240603). This control uses synthetic data only. In the enriched setting, mixed-client F1 was 71.02% versus 68.78% for companies on the primary data and 66.36% versus 67.36% on the replica. Neither partition wins consistently. All four combinations appear in the CSVs.

The counts view uses the original profile features. The enriched view adds seven observed fields, four ratios and deviations from earlier personal means. The extra signals reflect the generator's assumptions about workflow, not observed enterprise evidence. The model never sees hidden intent, campaign duration, scheduled state, scenario, label, company name or identity as inputs.

**Separate BA rule.** Maximizing balanced accuracy on validation produced 95.06% on the original employer test and 96.67% on the fresh draw. Precision fell to 17.86% and 20.16%, with 799.6 and 750.2 false alarms. This does not establish consistent performance above 95.55%. The F1 cutoff is preferable for this demo comparison.

## Protocol

Training uses 91,595 days (663 positive) and validation 23,481 (166 positive). The test period follows both. Every fit uses parallel FedXgbBagging, two probability-averaged components, each trained for 24 rounds with one new local tree per client per round. Each client contributes 48 of 240 trees. Depths 3 and 5, positive weights 2 and 10, per-client learning rate 0.08, 90% row and column sampling. Seeds 17, 29, 43, 59 and 71. Two separate validation cutoffs per fit maximize F1 or balanced accuracy. Both are fixed before test scoring. The training harness uses in-process clients and central validation. Traffic counts serialized model payload only. No TLS or production deployment was tested in this study.

[Validation choices](validation_lock.csv) · [Test runs](runs.csv) · [Per-site confusion counts](by_company.csv) · [Fit costs](costs.csv) · [Component costs](components.csv)

From the project environment choose a fresh output path. The experiment verifies the five original CSVs against their generator before fitting.

```sh
export OMP_NUM_THREADS=1
python -m src.companies.experiment --out /tmp/company-study-24
python -m src.companies.report --out /tmp/company-study-24
python -m pytest -q tests/test_companies.py
```
