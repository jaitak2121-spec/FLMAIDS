"""Validate frozen outputs and draw paired comparisons."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.companies.experiment import OUT, SEEDS


def report(out):
    x = pd.read_csv(out / "runs.csv")
    local = pd.read_csv(out / "by_company.csv")
    keys = ["cohort", "partition", "view", "objective"]
    counts = ["tn", "fp", "fn", "tp"]
    assert len(x) == 16 * len(SEEDS) and len(local) == len(x) * 5
    by = keys + ["seed"]
    pd.testing.assert_frame_equal(
        local.groupby(by)[counts].sum(), x.set_index(by)[counts].sort_index()
    )
    assert x.groupby("cohort").apply(lambda g: (g.tp + g.fn).nunique()).eq(1).all()
    for col, val in [
        ("accuracy", (x.tn + x.tp) / x[counts].sum(axis=1)),
        ("balanced", 0.5 * (1 + x.recall - x.fpr)),
        ("precision", x.tp / (x.tp + x.fp)),
        ("recall", x.tp / (x.tp + x.fn)),
        ("f1", 2 * x.tp / (2 * x.tp + x.fn + x.fp)),
    ]:
        np.testing.assert_allclose(x[col], val)
    metrics = [
        "accuracy",
        "balanced",
        "precision",
        "recall",
        "f1",
        "fpr",
        "ap",
        "roc",
        *counts,
    ]
    for name, frame, k in [("summary", x, keys), ("sites", local, keys + ["company"])]:
        m = frame.groupby(k)[metrics].agg(["mean", "std"])
        m.columns = ["_".join(z) for z in m.columns]
        m.to_csv(out / (name + ".csv"))
    costs = (
        pd.read_csv(out / "components.csv")
        .groupby(["partition", "view", "seed"])[
            ["train_s", "upload_bytes", "download_bytes", "model_bytes"]
        ]
        .sum()
    )
    costs["payload_MB"] = (costs.upload_bytes + costs.download_bytes) / 1e6
    costs.to_csv(out / "costs.csv")
    plt.rcParams.update({"font.family": "serif", "pdf.fonttype": 42, "font.size": 10})
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), layout="constrained")
    for ax, cohort in zip(axes, ["primary", "replica"]):
        d = x[(x.cohort == cohort) & (x.objective == "F1")]
        for j, (partition, view, title, color, pattern) in enumerate(
            [
                ("company", "counts", "Company · counts", "#255377", "xx"),
                ("company", "context", "Company · enriched", "#34763d", "//"),
                ("mixed", "context", "Mixed · enriched", "#953d36", ".."),
            ]
        ):
            scores = (
                d[(d.partition == partition) & (d["view"] == view)][
                    ["balanced", "precision", "recall", "f1"]
                ]
                * 100
            )
            bars = ax.bar(
                np.arange(4) + (j - 1) * 0.265,
                scores.mean(),
                0.26,
                yerr=scores.std(),
                capsize=2,
                edgecolor=color,
                facecolor="white",
                hatch=pattern,
                label=title,
            )
            ax.bar_label(bars, fmt="%.1f", padding=3, rotation=90, fontsize=8)
        ax.set_xticks(range(4), ["Balanced\naccuracy", "Precision", "Recall", "F1"])
        ax.set_title(
            "Original company simulation"
            if cohort == "primary"
            else "New simulated employees"
        )
        ax.set_ylim(0, 111)
        ax.set_axisbelow(True)
        ax.grid(axis="y", ls="--", alpha=0.4)
        ax.set_ylabel("Score (%)")
    axes[0].legend(ncol=3, bbox_to_anchor=(1, -0.14), loc="upper center", frameon=False)
    fig.savefig(out / "comparison.png", dpi=300, bbox_inches="tight")
    fig.savefig(out / "comparison.pdf", bbox_inches="tight")
    plt.close(fig)
    print(
        x.groupby(keys)[
            ["accuracy", "balanced", "precision", "recall", "f1", "fp", "tp"]
        ]
        .mean()
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, default=OUT)
    report(p.parse_args().out)
