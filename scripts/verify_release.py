"""Rebuild the final plots, statistics and tables in isolation. No model fitting."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RELEASE = BASE / "results/18_release"
PLOTS = ["comparison", "curves", "departments", "histograms", "recovery", "security"]
TABLES = ["principal", "comparators", "models", "security", "tables"]


def verify_metrics():
    selected = json.loads((RELEASE / "lock.json").read_text())["security_method"]
    security = pd.read_csv(RELEASE / "security.csv")
    assert selected == "FedXgbBagging" and security.method.eq(selected).all()
    assert (
        security.wire_bytes - security.payload_bytes == security.overhead_bytes
    ).all()
    sec = security[security["mode"] == "recovery"].set_index("seed")
    recovery = pd.read_csv(RELEASE / "recovery.csv")
    check = recovery[recovery.workflow == "sustained"].set_index("seed")
    pd.testing.assert_series_equal(sec.decisions_digest, check.decisions_digest)
    for label, count in [("benign", 21940), ("malicious", 154)]:
        assert (
            recovery[
                [label + "_" + s for s in ["direct", "carried", "held", "released"]]
            ]
            .sum(axis=1)
            .eq(count)
            .all()
        )
    for stem in (
        "controls",
        "detection",
        "cert",
        "replication",
        "departments",
        "validation",
        "control_validation",
    ):
        df = pd.read_csv(RELEASE / (stem + ".csv")).rename(
            columns={"balanced": "balanced_accuracy"}
        )
        positives = df.tp + df.fn
        negatives = df.tn + df.fp
        stats = {
            "recall": df.tp / positives,
            "precision": df.tp / (df.tp + df.fp),
            "accuracy": (df.tp + df.tn) / (positives + negatives),
            "fpr": df.fp / negatives,
            "balanced_accuracy": (df.tp / positives + df.tn / negatives) / 2,
            "f1": 2 * df.tp / (2 * df.tp + df.fp + df.fn),
        }
        for k, values in stats.items():
            np.testing.assert_allclose(
                df[k], values.fillna(0), rtol=0, atol=1e-12, err_msg=stem + " " + k
            )
    print("Verified confusion-derived metrics, method and access counts")


def verify_markdown():
    """Check both curated displays at their printed precision."""

    def rows(path, header):
        block = path.read_text().split("| " + header + " |", 1)[1].split("\n\n", 1)[0]
        return [
            [c.strip() for c in l.strip("|").split("|")] for l in block.splitlines()[2:]
        ]

    def check(cells, values):
        for cell, value in zip(cells, values, strict=True):
            if cell == "—":
                assert np.isnan(value)
                continue
            n = len(cell.partition(".")[2])
            assert abs(float(cell) - value) <= 0.5 * 10**-n + 1e-10, (cell, value)

    page = RELEASE / "README.md"
    stats = pd.read_csv(RELEASE / "summary.csv").set_index(
        ["study", "method", "metric"]
    )
    names = {"Bagging": "FedXgbBagging", "Cyclic": "FedXgbCyclic"}

    def get(study, method, k, col="mean"):
        return stats.loc[(study, names.get(method, method), k), col]

    metrics = ["balanced_accuracy", "precision", "recall", "f1"]
    table = rows(page, "Study | Method")
    assert len(table) == 10
    for source, method, *cells in table:
        method = method.removeprefix("Pooled ")
        study = (
            "Controls"
            if method not in names
            else "Fresh"
            if "Fresh" in source
            else "CERT"
            if "CERT" in source
            else "Clients"
        )
        check(
            cells,
            [100 * get(study, method, k) for k in ["accuracy", *metrics, "fpr"]]
            + [get(study, method, k) for k in ["pr_auc", "roc_auc"]],
        )
    costs = rows(page, "Study | Rounds or visits")
    front = rows(BASE / "README.md", "Test population and method")
    assert len(costs) == len(front) == 4
    for (label, steps, fit, payload, *cost), (name, *headline) in zip(
        costs, front, strict=True
    ):
        pop, method = label.split()
        study = "CERT" if pop == "CERT" else "Clients"
        assert name.endswith(method) and ("CERT" in name) == (study == "CERT")
        src = pd.read_csv(
            RELEASE / ("cert.csv" if study == "CERT" else "detection.csv")
        )
        assert src.loc[src.method == names[method], "steps"].eq(int(steps)).all()
        for cell, k in [(fit, "train_s"), (payload, "payload_mb")]:
            check(
                cell.split(" ± "),
                [get(study, method, k, col) for col in ("mean", "sample_sd")],
            )
        check(
            cost,
            [get(study, method, k) for k in ["infer_ms", "model_kb", "peak_rss_mb"]],
        )
        check(
            [c.split()[0].rstrip("%") for c in headline],
            [100 * get(study, method, k) for k in metrics]
            + [get(study, method, k) for k in ["train_s", "payload_mb"]],
        )
    modes = {
        "Hybrid fresh": "fresh",
        "Hybrid PSK": "psk",
        "Hybrid PSK + adaptive keys": "adaptive",
        "Persistent": "persistent",
        "Planned reconnect": "recovery",
    }
    tls = rows(page, "Mode | Full / resumed")
    assert {r[0] for r in tls} == set(modes)
    for label, *cells in tls:
        values = [
            np.nan
            if k == "resumed_ms" and get("TLS", modes[label], "resumed") == 0
            else get("TLS", modes[label], k)
            for k in [
                "full",
                "resumed",
                "full_ms",
                "resumed_ms",
                "fl_s",
                "wire_bytes",
                "overhead_bytes",
                "access_us",
            ]
        ]
        values[5:7] = [v / 1e6 for v in values[5:7]]
        check(" / ".join(cells).split(" / "), values)
    print("Verified 23 displayed rows in both READMEs")


def verify_artifacts():
    outputs = [name + ext for name in PLOTS for ext in (".png", ".pdf")]
    outputs.extend(name + ".tex" for name in TABLES)
    outputs.extend(["summary.csv", "paired.csv"])
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp)
        for f in RELEASE.glob("*.csv"):
            if f.name not in outputs:
                shutil.copyfile(f, dest / f.name)
        env = {**os.environ, "FLMAIDS_OUTPUT": tmp, "MPLCONFIGDIR": str(dest / "mpl")}
        subprocess.run(
            [sys.executable, "-m", "src.application.release_report"],
            cwd=BASE,
            env=env,
            check=True,
        )
        changed = [
            f for f in outputs if (RELEASE / f).read_bytes() != (dest / f).read_bytes()
        ]
        if changed:
            raise ValueError(
                f"Rebuild differs for {changed}. Check input records, versions and rendering environment."
            )
        print(f"Rebuild matched {len(outputs)} files byte for byte")
    expected = {name + ".pdf" for name in PLOTS} | {
        p.name for p in RELEASE.glob("*.tex")
    }
    with ZipFile(BASE / "results/FLMAIDS-Overleaf.zip") as package:
        if (
            sorted(package.namelist()) != sorted(expected)
            or package.testzip() is not None
        ):
            raise ValueError("Overleaf package inventory or integrity mismatch")
        for name in expected:
            if package.read(name) != (RELEASE / name).read_bytes():
                raise ValueError("Overleaf package differs: " + name)
    print(f"Verified {len(expected)} Overleaf files")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions")
    verify_metrics()
    verify_markdown()
    verify_artifacts()
