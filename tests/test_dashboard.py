"""Keep publication links, scores and historical labels aligned with aggregate evidence."""

import re
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.result_tables import BASE, ROOT, STUDY
from scripts.verify_dashboard import verify_book, verify_links, verify_metrics


def test_public_dashboard_offline():
    verify_links()
    verify_metrics()
    verify_book()


def test_original_contributor_paths_and_study_inventory():
    catalog = (ROOT / "historical/INDEX.md").read_text()
    for entry in BASE.glob("*.csv"):
        assert f"../../{entry}" in catalog
    for entry in Path("hybrid_krish/results").glob("table*.csv"):
        assert f"../../{entry}" in catalog
    for folder in ("krish", "hybrid_krish"):
        assert f"({folder}/README.md)" in Path("README.md").read_text()


def test_detection_table_precision_and_recall():
    rows = pd.read_csv(STUDY / "models.csv")
    page = (ROOT / "README.md").read_text()
    for a in rows.itertuples():
        name = {
            "Central": "Pooled",
            "Cyclic": "Cyclic",
            "Bagging": "Bagging 120",
            "Selected": "Bagging 90",
        }[a.name]
        line = next(
            s for s in page.splitlines() if s.startswith("| " + name) and "%" in s
        )
        displayed = [float(v) for v in re.findall(r"(\d*\.\d+)(?: ± [0-9.]+)?%", line)]
        expected = [
            100 * x
            for x in [a.accuracy, a.balanced, a.precision, a.recall, a.f1, a.fpr]
        ]
        np.testing.assert_allclose(displayed, expected, rtol=0, atol=0.0051)
