# Reproduce the dashboard

Build the primary study publication files from the verified aggregates.

~~~bash
python -m scripts.blend_report
python -m scripts.blend_book
python -m scripts.comparison_order
~~~

To repeat measurements, use the [locked blend instructions](../../docs/blend/README.md). The reproduction steps below preserve the earlier 90-tree experiment.

[Results](../README.md) · [Environment, restricted data and timing](../../docs/paper/METHODS.md) · [Original experiment script](../../scripts/paper.sh)

Start in the repository root with the documented Python environment. These commands consume the published CSVs and never start a fit.

~~~bash
bash scripts/paper.sh --summarize
python -m scripts.result_tables
python -m scripts.result_book
python -m scripts.verify_dashboard
~~~

The first command rebuilds the original statistics, 18 figure pairs and LaTeX. The second exports two mean tables, one primitive estimate table and four new figure pairs. The third builds the print edition. The last command validates the public outputs, cross-references, sample counts and policy decisions. All new exports use decimal units. Inference covers 84,029 rows per warm call. The per-seed CSVs retain source precision.

**Restricted replay only.** On a clean disposable checkout with authorized CERT inputs, choose one mode.

~~~bash
bash scripts/paper.sh --replay
python -m scripts.result_curves
python -m scripts.result_tiers
python -m scripts.result_tables
python -m scripts.result_book
python -m scripts.verify_dashboard
~~~

Use `--full` instead of `--replay` to repeat selection. Hardware-dependent eligibility can change the winner. The new figure replay is specific to the published 48-feature configuration. A changed winner needs a new study description. Use the precomputed aggregate grid when distributing the paper. The public repository includes no per-person features, probabilities or signing material.

[Archive and test setup](../../docs/paper/METHODS.md) · [Regression results](../11_security_validation/TESTS.md) · [Statistical definitions](../10_statistical_analysis/README.md)
