"""Generate the matched report from aggregate files without fitting any models."""

from pathlib import Path

import numpy as np
import pandas as pd

from src.application.final_report import METHODS, datasets, figures, summarize, tables
from src.application.report import COLORS, OUT, plt, save


def run():
    data = datasets()
    ctr = pd.read_csv(OUT / "controls.csv")
    ctr["model_kb"] = ctr.model_bytes / 1000
    extra = {"Controls": ctr, "Fresh": pd.read_csv(OUT / "replication.csv")}
    old = pd.read_csv(Path("results/17_review/cert.csv")).drop(columns="train_s")
    pd.testing.assert_frame_equal(
        old, pd.read_csv(OUT / "cert.csv")[old.columns], check_exact=True
    )
    s = pd.read_csv(OUT / "security.csv")
    r = pd.read_csv(OUT / "recovery.csv")

    def subset(name):
        return r[r.workflow == name].set_index("seed")

    h = (
        subset("sustained")
        .join(subset("single").add_prefix("single_"))
        .join(subset("missing").add_prefix("baseline_"))
        .reset_index()
    )
    summarize({**data, **extra}, s, release=True)
    tables(data, s, h, extra)
    figures(data, s, h, release=True)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.1), layout="constrained")
    for ax, (study, d) in zip(axes, data.items(), strict=True):
        bins = np.linspace(100 * d.f1.min() - 0.25, 100 * d.f1.max() + 0.25, 7)
        ax.hist(
            [100 * d[d.method == m].f1 for m in METHODS],
            bins=bins,
            color=COLORS,
            label=["Bagging", "Cyclic"],
        )
        ax.set(
            title=study + "  /  F1 distribution", xlabel="Test F1 (%)", ylabel="Runs"
        )
        ax.set_yticks(range(int(ax.get_ylim()[1]) + 2))
        ax.legend(fontsize=8, frameon=False)
    save(fig, "histograms")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.2), layout="constrained")
    dep = pd.read_csv(OUT / "departments.csv")
    for ax, k in zip(axes, ["recall", "precision"], strict=True):
        for i, m in enumerate(METHODS):
            g = dep[dep.method == m].groupby("site", sort=False)[k]
            ax.bar(
                np.arange(5) + 0.36 * (i - 0.5),
                g.mean() * 100,
                width=0.36,
                yerr=g.std() * 100,
                capsize=2,
                color=COLORS[i],
                label=m[6:],
            )
        ax.set_xticks(range(5), g.mean().index)
        ax.set(
            title="Independent clients  /  " + k,
            ylabel="Test score (%)",
            ylim=(0, 124),
            yticks=range(0, 101, 20),
        )
        ax.legend(ncol=2, frameon=False, loc="upper right", fontsize=8)
    save(fig, "departments")


if __name__ == "__main__":
    run()
