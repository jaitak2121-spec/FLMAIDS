"""Offline public evidence checks. Execute from the repository root."""

import csv
import re
from pathlib import Path
from urllib.parse import unquote

import numpy as np
import pandas as pd
from PIL import Image

from scripts.result_tables import ARMS, CHART, ORDER, STUDY

ROOT = Path("results")
PAPER = Path("docs/paper")


def verify_links():
    pages = [
        Path("README.md"),
        ROOT / "README.md",
        *ROOT.glob("[01]*/*.md"),
        STUDY / "print/README.md",
        *(ROOT / "historical").glob("*.md"),
        *PAPER.glob("*.md"),
    ]
    total = 0
    for page in pages:
        for link in re.findall(r"\]\(([^)]+)\)", page.read_text()):
            if link.startswith("https://"):
                continue
            path, _, anchor = unquote(link).partition("#")
            dest = (page.parent / path).resolve() if path else page
            assert dest.exists(), (page, link)
            if anchor and dest.suffix == ".md":
                ids = {
                    re.sub(r"[^\w -]", "", t.lower()).replace(" ", "-")
                    for t in re.findall("^#+ (.*)$", dest.read_text(), re.MULTILINE)
                }
                assert anchor in ids, (page, link, ids)
            total += 1
    print("Checked local references", total)
    source = ROOT / "historical/INDEX.md"
    files = re.findall(r"\]\(([^)]*\.csv)\)", source.read_text())
    assert len(files) == len(set(files))
    for file in files:
        with (source.parent / file).open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream)
            n = len(next(rows))
            count = 0
            for row in rows:
                if row:
                    assert len(row) == n, (file, rows.line_num)
                    count += 1
            assert count, file
    print("Checked CSV sources", len(files))
    gallery = (STUDY / "README.md").read_text().split("## Figure gallery")[-1]
    png = re.findall(r"\]\(([^)]+\.png)\)", gallery)
    assert len(set(png)) == len(png) == 22
    for link in png:
        path = STUDY / link
        pdf = path.with_suffix(".pdf")
        assert (
            pdf.read_bytes().startswith(b"%PDF-")
            and str(pdf.relative_to(STUDY)) in gallery
        )
        with Image.open(path) as image:
            assert min(image.info["dpi"]) >= 299 and image.width > 1400
            image.verify()
    print("Checked standalone figure pairs", len(png))


def verify_book():
    folder = STUDY / "print"
    assert (folder / "FLMAIDS_results.pdf").read_bytes().startswith(b"%PDF")
    pages = ["detection", "scenarios", "costs", "employee", "transport"]
    for page in pages:
        assert (folder / f"{page}.pdf").read_bytes().startswith(b"%PDF")
        with Image.open(folder / f"{page}.png") as image:
            assert min(image.info["dpi"]) >= 299
            image.verify()
    accounts = pd.read_csv(CHART / "accounts.csv")
    assert accounts.malicious_accounts.eq(18).all()
    assert accounts.detected_accounts.between(0, 18).all()
    raw = pd.read_csv(PAPER / "models.csv").query("window=='full'")
    found = accounts.merge(
        raw, left_on=["model", "seed"], right_on=["name", "seed"], validate="1:1"
    )
    assert len(found) == 40 and found.detected_days.eq(found.tp).all()
    mean = found.groupby("model").mean(numeric_only=True).loc[ORDER]

    def check(file, values):
        shown = pd.read_csv(folder / file).iloc[:, 1:]
        np.testing.assert_allclose(
            shown, values, atol=1e-12, rtol=1e-12, equal_nan=True
        )

    check(
        "table1.csv",
        np.column_stack(
            (
                100
                * mean[
                    [
                        "accuracy",
                        "balanced",
                        "precision",
                        "recall",
                        "f1",
                        "pr_auc",
                        "roc_auc",
                        "fpr",
                    ]
                ],
                mean.detected_accounts,
            )
        ),
    )
    check(
        "scenario_recall.csv",
        100 * mean[["recall1", "recall2", "recall3", "pr_auc", "f1"]],
    )
    check(
        "table2.csv",
        mean[
            [
                "rounds",
                "seconds",
                "infer_ms",
                "rss_mb",
                "model_bytes",
                "payload",
                "balanced",
            ]
        ]
        * [1, 1, 1, 1, 0.001, 1e-6, 100],
    )
    gate = pd.read_csv(PAPER / "access.csv").groupby("policy").mean(numeric_only=True)
    check(
        "table3.csv",
        gate.loc[
            ["static", "E5", "E6"],
            ["tp", "fp", "fn", "benign_challenges", "mean_us", "p95_us"],
        ],
    )
    arms = pd.read_csv(PAPER / "transport.csv").groupby("arm").mean(numeric_only=True)
    check(
        "table4.csv",
        arms.loc[
            ARMS,
            [
                "seconds",
                "wire_bytes",
                "full_ms",
                "resumed_ms",
                "write_ms",
                "read_ms",
                "rss_mb",
            ],
        ]
        * [1, 1e-6, 1, 1, 1, 1, 1],
    )
    tiers = pd.read_csv(ROOT / "07_ewma_and_access_control/tiers.csv")
    assert len(tiers) == 20 and not tiers.duplicated(["seed", "label"]).any()
    assert tiers[["tier1", "tier2", "tier3", "tier4"]].sum(axis=1).eq(tiers.days).all()
    for label, metric in [("Benign", "fp"), ("Malicious", "tp")]:
        n = tiers[tiers.label == label].set_index("seed").tier4.sort_index()
        for policy in ("E5", "E6"):
            z = (
                pd.read_csv(PAPER / "access.csv")
                .query("policy==@policy")
                .set_index("seed")
                .sort_index()
            )
            np.testing.assert_array_equal(n, z[metric])
    print("Checked five spreads, five data tables, account coverage and tier counts")


def verify_metrics():
    models = pd.read_csv(PAPER / "models.csv").query("window=='full'")
    transport = pd.read_csv(PAPER / "transport.csv")
    for frame, group, arms, table in [
        (models, "name", ORDER, "models"),
        (transport, "arm", ARMS, "security"),
    ]:
        assert set(frame[group]) == set(arms)
        assert frame.groupby(group).seed.nunique().eq(10).all()
        assert not frame.duplicated([group, "seed"]).any()
        means = frame.groupby(group).mean(numeric_only=True)
        saved = pd.read_csv(STUDY / (table + ".csv")).set_index(group)
        cols = means.columns.intersection(saved.columns)
        np.testing.assert_allclose(
            means.loc[saved.index, cols],
            saved[cols],
            atol=1e-12,
            rtol=1e-12,
            equal_nan=True,
        )
    np.testing.assert_allclose(models.balanced, (models.recall + 1 - models.fpr) / 2)
    np.testing.assert_allclose(
        models.f1, 2 * models.tp / (2 * models.tp + models.fp + models.fn)
    )
    assert (models.tp + models.fn == 244).all() and (
        models.fp + models.tn == 83785
    ).all()
    assert transport.identical.all() and transport.resumed_n.sum() == 1700
    display = pd.read_csv(CHART / "curves.csv")
    assert len(display) == 8008 and display["count"].eq(10).all()
    for (name, curve), g in display.groupby(["model", "curve"]):
        assert name in ORDER and curve in ("PR", "ROC")
        np.testing.assert_allclose(g.x, np.linspace(0, 1, 1001))
        assert g["mean"].between(0, 1).all() and g["std"].ge(0).all()
    print("Checked model, transport, detection counts and display grids")


if __name__ == "__main__":
    verify_links()
    verify_metrics()
    verify_book()
