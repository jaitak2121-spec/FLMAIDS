"""Create a separate set of analysis figures, with no writes to benchmark outputs."""

from unittest.mock import patch

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from sklearn.metrics import precision_recall_curve, roc_curve

from src.unified import figures as figs
from src.unified.diagnostics import OUT, PAIRS, PUBLIC
from src.unified.learning import METHODS, TREES

PALETTE = ["#184d83", "#b45112", "#008671", "#852e78", "#80640f", "#58697e"]
STYLES = ["-", "--", "-.", ":", "--", "-"]


def save(fig, key):
    path = OUT / "figures"
    path.mkdir(parents=True, exist_ok=True)
    fig.savefig(path / f"{key}.svg", bbox_inches="tight", metadata={"Date": None})
    svg = path / f"{key}.svg"
    svg.write_text(
        "\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n"
    )
    if key in ["paired", "matrices", "precision-recall", "validation", "roc"]:
        fig.savefig(path / f"{key}.png", bbox_inches="tight", dpi=300)
    plt.close(fig)


def pairs():
    data = pd.read_csv(OUT / "differences.csv")
    robust = pd.read_csv(OUT / "robustness.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.10, right=0.97, top=0.71, bottom=0.21, wspace=0.1)
    fig.suptitle(
        "Paired F1 differences on the same 84,029 days", fontsize=15, weight="bold"
    )
    for ax, (mode, a, b), t in zip(axes, PAIRS, ["Department", "Random users"]):
        v = data.loc[data["mode"] == mode, "f1"].to_numpy()
        r = robust.loc[robust["mode"] == mode].iloc[0]
        ax.set_title(f"{t}   /   {a} − {b}", fontsize=11)
        ax.axvline(0, lw=1, c="#576576")
        ax.axhspan(-0.54, 0.54, color="#edf2f6")
        ax.hlines(0, r.account_p025, r.account_p975, lw=2, color="#21364a")
        ax.scatter(r["mean"], 0, marker="D", color="#21364a", zorder=3)
        for i, val in enumerate(v):
            color = "#007d6b" if val > 0 else "#b64d17"
            ax.hlines(3 - i, 0, val, color=color, lw=2)
            ax.scatter(val, 3 - i, s=40, color=color, zorder=3)
            ax.annotate(
                f"{val:+.3f}",
                (val, 3 - i),
                xytext=(8 if val > 0 else -8, 0),
                textcoords="offset points",
                va="center",
                ha="left" if val > 0 else "right",
                color=color,
            )
        ax.text(r["mean"], 0.27, f"{r['mean']:+.3f}", ha="center", fontsize=9)
        ax.set(
            yticks=[3, 2, 1, 0],
            yticklabels=["Seed 17", "Seed 29", "Seed 43", "Mean"],
            xlim=(-0.245, 0.245),
            ylim=(-0.55, 3.55),
        )
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.text(
        0.53,
        0.035,
        "Positive values favor the first method. Whiskers show the middle 95% of paired account resamples.",
        ha="center",
        fontsize=9,
    )
    save(fig, "paired")


def curves(df, kind):
    title = {
        "precision-recall": "Test precision and recall",
        "roc": "Test ROC at low false positive rates",
        "validation": "Validation average precision by training progress",
    }[kind]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8.4))
    fig.suptitle(title, fontsize=16, weight="bold", y=0.985)
    fig.subplots_adjust(
        left=0.08, right=0.98, top=0.89, bottom=0.11, wspace=0.21, hspace=0.64
    )
    for i, models in enumerate(
        [[m for m in METHODS if m in TREES], [m for m in METHODS if m not in TREES]]
    ):
        for ax, mode, t in zip(axes[i], figs.MODES, figs.TITLES):
            ax.set_title(t + "   /   " + ["Trees", "Neural networks"][i], fontsize=11)
            ax.grid(alpha=0.18)
            for j, m in enumerate(models):
                lines = []
                for row in df[
                    (df.method == m) & df["mode"].isin([mode, "pooled"])
                ].itertuples():
                    path = figs.ROOT / str(row.seed) / row.mode / m
                    if kind == "validation":
                        h = pd.read_csv(path / str(row.rate) / "history.csv")
                        grid = h.step.to_numpy() * 100 / h.step.max()
                        lines.append(h.val_ap.to_numpy())
                    else:
                        with np.load(path / "predictions.npz") as z:
                            y, p = z["y"], z["p"]
                        if kind == "roc":
                            x, v, _ = roc_curve(y, p, drop_intermediate=False)
                            grid = np.geomspace(1e-5, 1, 701)
                        else:
                            v, x, _ = precision_recall_curve(y, p)
                            x, v = x[::-1], v[::-1]
                            grid = np.linspace(0, 1, 977)
                        lines.append(np.interp(grid, x, v))
                ax.plot(
                    grid,
                    np.mean(lines, axis=0),
                    color=PALETTE[j],
                    ls=STYLES[j],
                    label=m,
                    marker=figs.MARKS[j],
                    markevery=max(1, len(grid) // 8),
                    ms=3.6,
                    lw=1.9,
                )
            if kind == "roc":
                ax.set(
                    xscale="log",
                    xlabel="False positive rate (log scale)",
                    ylabel="Mean recall",
                    xlim=(1e-5, 1),
                    ylim=(-0.01, 1.03),
                )
                ax.plot(grid, grid, color="#777777", lw=0.8, ls=":")
            elif kind == "validation":
                ax.set(
                    xlabel="Training budget used (%)",
                    ylabel="Mean validation AP",
                    xlim=(0, 101),
                    ylim=(0, [0.69, 0.066][i]),
                )
            else:
                ax.axhline(y.mean(), color="#888888", ls=":", lw=0.8)
                ax.set(
                    xlabel="Recall",
                    ylabel="Mean precision (log scale)" if i else "Mean precision",
                    yscale="log" if i else "linear",
                    xlim=(-0.01, 1.01),
                    ylim=(0.002, 1.03) if i else (-0.005, 1.03),
                )
        fig.legend(
            *axes[i, 0].get_legend_handles_labels(),
            ncol=len(models),
            loc="center",
            bbox_to_anchor=(0.52, [0.503, 0.023][i]),
            fontsize=9,
        )
    save(fig, kind)


def matrices(df):
    fig, axes = plt.subplots(5, 4, figsize=(12, 12.6))
    fig.subplots_adjust(
        top=0.91, bottom=0.08, left=0.07, right=0.99, wspace=0.5, hspace=0.67
    )
    fig.suptitle(
        "Confusion matrices   /   mean test days per fit",
        fontsize=16,
        weight="bold",
        y=0.99,
    )
    for j, mode in enumerate(figs.MODES):
        fig.text(
            [0.29, 0.77][j],
            0.947,
            figs.TITLES[j],
            ha="center",
            fontsize=12,
            weight="bold",
            color="#00796e",
        )
        means = (
            df[df["mode"].isin([mode, "pooled"])]
            .groupby("method")
            .mean(numeric_only=True)
        )
        for i, m in enumerate(METHODS):
            ax = axes[i // 2, 2 * j + i % 2]
            arr = means.loc[m, ["tn", "fp", "fn", "tp"]].to_numpy().reshape(2, 2)
            frac = arr / arr.sum(1, keepdims=True)
            ax.imshow(frac, vmin=0, vmax=1, cmap="Blues", aspect="auto")
            ax.set_title(m, fontsize=10, pad=6)
            ax.set(
                xticks=[0, 1],
                yticks=[0, 1],
                xticklabels=["Neg", "Pos"],
                yticklabels=["Neg", "Pos"],
            )
            ax.tick_params(length=0, labelsize=8)
            for (a, b), v in np.ndenumerate(arr):
                ax.text(
                    b,
                    a,
                    f"{v:,.1f}",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color="white" if frac[a, b] > 0.55 else "#102639",
                )
    fig.add_artist(
        Line2D(
            [0.53, 0.53],
            [0.065, 0.957],
            transform=fig.transFigure,
            color="#cad5dd",
            lw=1,
        )
    )
    fig.text(
        0.52,
        0.022,
        "Rows = actual class    ·    Columns = prediction    ·    Shading = fraction within row    ·    Pooled baselines repeat in both panels",
        ha="center",
        fontsize=9,
    )
    save(fig, "matrices")


if __name__ == "__main__":
    df = pd.read_csv(PUBLIC / "runs.csv")
    pairs()
    for kind in ["precision-recall", "roc", "validation"]:
        curves(df, kind)
    matrices(df)
    with (
        patch.object(figs, "save", save),
        patch.object(figs, "LABEL", {"Autoencoder": "Fed. autoencoder"}),
    ):
        figs.paired(
            df,
            ["recall", "f1", "pr_auc"],
            "distribution",
            "Mean detection performance ± one seed SD",
            ["Recall", "F1", "PR-AUC"],
        )
        figs.matrices(df)
        figs.paired(
            df,
            ["bytes"],
            "communication",
            "Model payload per fit · FedTree uses a proxy",
            ["MB"],
            1e6,
            True,
        )
        figs.tradeoff(df)
