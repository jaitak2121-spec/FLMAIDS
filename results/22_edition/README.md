# Study 22 · Frozen detector and recent employee behaviour

[All comparisons](summary.csv) · [Implementation](../../src/edition) · [Five clients](../../synthetic/departments/README.md)

The default stays unchanged. Ten CERT Bagging replays matched the stored prediction arrays. The alternative improves F1 but sacrifices recall. Both independent-client candidates catch more malicious days, with more false alarms and lower ordinary accuracy. Use the baseline for the live demonstration.

| Evaluation | Balanced accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| CERT Bagging frozen |98.72%|86.01%|97.50%|91.07%|
| CERT Bagging sensitivity |98.06%|89.50%|96.15%|92.40%|
| CERT Cyclic frozen |98.75%|86.14%|97.54%|91.29%|
| Synthetic Bagging baseline |77.90%|70.28%|55.97%|62.16%|
| Synthetic Bagging sequence |79.82%|64.65%|59.87%|62.14%|
| Synthetic Cyclic baseline |79.56%|65.26%|59.35%|61.66%|
| Synthetic Cyclic sequence |82.95%|58.67%|66.23%|61.98%|

## Results map

- [Three-seed original screen](screen.csv), [per-run combined data](combined.csv), [paired differences](paired.csv), [costs by component](costs.csv). Rates in CSV are fractions. Intervals reflect model variation on shared observations only.
- [CERT validation](cert_validation.csv), [choices](cert_locked.csv), [checkpoint replay](cert_replay.csv), [archived fits and timings](../20_investigation/cert.csv). No retraining or test-driven selection. The alternative is retrospective.
- [Synthetic validation](validation.csv), [choices](locked.csv), [onsets and confusion counts](runs.csv), [local runs](departments.csv), [local summary](site_summary.csv). Population 0 is the original. Seeds 20310401–20310403 generate three further populations under the same process. Transfer estimates reuse five trained seeds. The 78.17% Bagging value is seed 17 alone. [Prior bulk audit](../21_bulk/README.md).
- [Detection](detection.png), [curves](curves.png), [matrices](confusion.png), [sites](sites.png), [transport](transport.png). Vector plots and editable tables are under [paper](paper). CERT curves come from Study 20. Synthetic curves use population 0.
- [Employee gate](access.csv), [transport replay](transport.csv), [secured fits](secured_fit.csv) summarize existing experiments with the original detector. [Protocol](../13_two_layer/README.md). The candidate detectors have no new security measurements.

## Reproduce

Use the configured repository environment with archived private CERT features, model checkpoints and score arrays. The synthetic study alone can run without CERT. The report also needs the historical summary and curve files. Run from repository root in a new output folder. Timings vary.

```sh
export EDITION="$(mktemp -d "$PWD/results/edition-repeat-XXXXXX")"
export OMP_NUM_THREADS=1
python -m src.edition.study
python -m src.edition.cert
python -m src.edition.report
```

The report builds numeric tables and graphs. The unpublished manuscript and Overleaf sources are distributed separately. For the isolated demonstration with the project environment and TLS dependencies installed, use the following commands from repository root.

```sh
export FLMAIDS_OUTPUT="$(mktemp -d "$PWD/results/demo-repeat-XXXXXX")"
cp results/20_investigation/{lock.json,detection.csv} "$FLMAIDS_OUTPUT/"
bash scripts/flmaids.sh --dashboard "$FLMAIDS_OUTPUT/dashboard.html"
```

The observed replay verified five local clients, global predictions, five full and twenty resumed connections. It uses the original synthetic Bagging configuration. The security replay and CERT timing tables are separate studies.

## Companion figures

[Six-method comparison](overview.png) · [Frozen CERT metrics](optimized.png) · [Resource costs](resources.png) · [Scenario recall and paired F1](scenario.png) · [Scenario summary](scenarios.csv)
