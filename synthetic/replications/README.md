# Independent transfer populations

[20260811](20260811/) · [20260812](20260812/) · [20260813](20260813/) · [Counts and SHA-256](manifest.csv) · [Scores](../../results/20_investigation/replication.csv)

Each seed folder holds five gzip-compressed CSVs for HR, Finance, IT, Operations and Sales. All use the unchanged [generator, assumptions and column dictionary](../departments/README.md). These are independent draws from the same simulator. They contain no CERT records. Employees with the same synthetic identifier in different draws are unrelated. Never join across populations using employee ID alone.

Use January–October only as earlier activity history in each new population. November–December supplies 22,103, 22,047 and 22,160 evaluation days respectively, including 176, 170 and 131 positive days. No refitting or threshold selection takes place on these populations. The [exporter](../../src/investigation/export.py) verifies each decompressed file against regeneration. Run it from the root with `.venv/bin/python -m src.investigation.export`.
