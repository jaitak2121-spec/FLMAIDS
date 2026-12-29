"""Aggregate paired experiments and render companion tables and vector plots."""

import matplotlib
import numpy as np
import pandas as pd
from scipy.stats import t

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

from src.bulk.fit import ARMS, OUT
from src.departments.generate import ROOT


def run():
    read = lambda name: pd.read_csv(OUT / (name + ".csv"))
    d = read("scores")
    sites = read("clients")
    keys = ["population", "arm", "rule", "seed"]
    cells = ["tn", "fp", "fn", "tp", "first_tp", "first_n", "bulk_fp", "ordinary_fp"]
    pd.testing.assert_frame_equal(
        d.set_index(keys)[cells].sort_index(), sites.groupby(keys)[cells].sum()
    )
    assert (d.fp == d.bulk_fp + d.ordinary_fp).all()
    assert (d.tp == d.first_tp + d.continued_tp).all()
    assert len(d[d.population.eq(ROOT)]) == 120
    cols = [
        "accuracy",
        "balanced_accuracy",
        "precision",
        "recall",
        "f1",
        "fpr",
        "average_precision",
        "first_recall",
        "continued_recall",
        "bulk_fpr",
    ] + cells
    groups = ["arm", "rule"]
    original = d[d.population.eq(ROOT)]
    fresh = (
        d[d.population.ne(ROOT)]
        .groupby(groups + ["population"])[cols]
        .mean()
        .reset_index()
    )
    intervals = []
    for scope, df, index in [
        ("historical", original, "seed"),
        ("transfer", fresh, "population"),
    ]:
        base = df.query("arm=='Original' and rule=='F1'").set_index(index)[cols]
        for (arm, rule), sub in df.groupby(groups):
            data = sub.set_index(index)[cols]
            diff = data - base
            for col in cols:
                delta = diff[col].mean()
                w = t.ppf(0.975, len(data) - 1) * diff[col].sem()
                intervals.append(
                    [
                        scope,
                        arm,
                        rule,
                        col,
                        len(data),
                        data[col].mean(),
                        data[col].std(),
                        delta,
                        delta - w,
                        delta + w,
                    ]
                )
    pd.DataFrame(
        intervals,
        columns=[
            "scope",
            "arm",
            "rule",
            "measure",
            "n",
            "mean",
            "sd",
            "difference",
            "lower",
            "upper",
        ],
    ).to_csv(OUT / "paired.csv", index=False)
    fresh.to_csv(OUT / "transfer.csv", index=False)
    sites[sites.population.eq(ROOT)].groupby(groups + ["site"])[cols].mean().to_csv(
        OUT / "site_means.csv"
    )
    costs = read("validation")
    costs["MB"] = (costs.upload + costs.download) / 1e6
    m = (
        original.groupby(groups)[cols]
        .mean()
        .join(costs.groupby(groups)[["trees", "MB", "fit_s"]].mean())
    )
    m.to_csv(OUT / "means.csv")
    x = m.xs("F1", level="rule").loc[list(ARMS)]
    rates = ["balanced_accuracy", "precision", "recall", "f1", "first_recall"]
    lines = [
        r"\begin{tabular}{lrrrrrrr}\hline",
        "Model & BA & Precision & Recall & F1 & First & Bulk FP & FP " + r"\\ \hline",
    ]
    for name, r in x.iterrows():
        lines.append(
            name
            + " & "
            + " & ".join(
                [f"{100 * r[k]:.2f}" for k in rates]
                + [f"{r[k]:.1f}" for k in ["bulk_fp", "fp"]]
            )
            + r" \\"
        )
    (OUT / "comparison.tex").write_text(
        "\n".join(lines + [r"\hline\end{tabular}"]) + "\n"
    )
    plt.rcParams.update({"font.family": "serif", "font.size": 10, "pdf.fonttype": 42})
    with PdfPages(OUT / "report.pdf") as pdf:

        def finish(fig, name, title, note):
            fig.suptitle(
                title,
                x=0.055,
                y=0.965,
                ha="left",
                fontsize=17,
                weight="bold",
                color="#163e5d",
            )
            fig.text(0.055, 0.035, note, fontsize=10)
            fig.savefig(OUT / (name + ".png"), dpi=300)
            fig.savefig(OUT / (name + ".pdf"))
            pdf.savefig(fig)
            plt.close(fig)

        fig, axs = plt.subplots(1, 3, figsize=(12, 7), sharey=True)
        fig.subplots_adjust(left=0.205, right=0.97, bottom=0.18, top=0.81, wspace=0.19)
        for ax, metric, label, c in zip(
            axs,
            ["f1", "first_tp", "fp"],
            ["F1 (%)", "First detections / 61", "False alarms / 21,940"],
            ["#205684", "#06796a", "#9b481e"],
            strict=True,
        ):
            vals = x[metric] * (100 if metric == "f1" else 1)
            bars = ax.barh(vals.index, vals, color="white", hatch="///", edgecolor=c)
            ax.bar_label(bars, fmt="%.1f", padding=3)
            ax.set_xlim(0, vals.max() * 1.24)
            ax.set_title(label)
            ax.spines[["top", "right"]].set_visible(False)
        axs[0].invert_yaxis()
        finish(
            fig,
            "comparison",
            "Five departments   /   Detection and alert burden",
            "Mean of five fits on the original test window. Each cutoff maximizes validation F1. Only validation determined selection.\nMore trees reduced false alarms but missed additional first days. The original configuration remained selected.",
        )
        fig, axs = plt.subplots(2, 3, figsize=(12, 7))
        fig.subplots_adjust(
            top=0.81, bottom=0.17, wspace=0.5, hspace=0.61, left=0.09, right=0.95
        )
        for ax, name in zip(
            axs.flat,
            ["Original", "900 trees", "Peer", "Combined", "Local ratio", "Compact"],
            strict=True,
        ):
            a = x.loc[name, ["tn", "fp", "fn", "tp"]].to_numpy().reshape(2, 2)
            ax.imshow(
                a / a.sum(axis=1)[:, None], vmin=0, vmax=1, cmap="Blues", aspect="auto"
            )
            for (i, j), v in np.ndenumerate(a):
                ax.text(
                    j,
                    i,
                    f"{v:,.1f}",
                    ha="center",
                    va="center",
                    color="white" if v / a[i].sum() > 0.5 else "#102e42",
                    fontsize=13,
                )
            ax.set(
                xticks=[0, 1],
                xticklabels=["Clear", "Alert"],
                yticks=[0, 1],
                yticklabels=["Benign", "Incident"],
                title=name,
            )
        finish(
            fig,
            "confusion",
            "Observed class and predicted alert   /   Confusion matrices",
            "Cells show mean counts over five model seeds. Shading shows within-row proportions. Each run scores 22,094 days.\nAll configurations and both threshold rules appear in scores.csv, with site-specific counts in clients.csv.",
        )
        fig, axs = plt.subplots(1, 2, figsize=(12, 7), sharey=True)
        fig.subplots_adjust(top=0.81, left=0.16, bottom=0.2, right=0.96)
        for ax, k, title in zip(
            axs, ["f1", "first_recall"], ["F1 (%)", "First-day recall (%)"], strict=True
        ):
            for j, name in enumerate(["Original", "900 trees", "Peer", "Combined"]):
                z = (
                    sites.query("population==@ROOT and arm==@name and rule=='F1'")
                    .groupby("site")[k]
                    .mean()
                    * 100
                )
                ax.barh(
                    np.arange(5) + j * 0.19,
                    z,
                    height=0.18,
                    label=name,
                    color=["#184568", "#008175", "#cd782d", "#785391"][j],
                )
                ax.set(
                    yticks=np.arange(5) + 0.285,
                    yticklabels=z.index,
                    xlim=(0, 100),
                    title=title,
                )
        fig.legend(
            *axs[0].get_legend_handles_labels(),
            ncol=4,
            loc="lower center",
            bbox_to_anchor=(0.5, 0.09),
        )
        finish(
            fig,
            "departments",
            "Local performance   /   Original employee population",
            "Five paired seeds. First-day counts are small. Each employee contributes only to their own department.",
        )


if __name__ == "__main__":
    run()
