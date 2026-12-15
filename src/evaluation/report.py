"""Summarize paired experiments without pooling overlapping holdouts."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

root = Path("results/main")
plt.rcParams.update(
    {
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "figure.dpi": 125,
    }
)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(root / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


def main():
    df = pd.read_csv(root / "comparison.csv")
    if (root / "fedtree.csv").exists():
        df = pd.concat([df, pd.read_csv(root / "fedtree.csv")], ignore_index=True)
    df.to_csv(root / "all.csv", index=False)
    fields = [
        "accuracy",
        "precision",
        "recall",
        "f1",
        "pr_auc",
        "ap",
        "roc_auc",
        "fpr",
        "seconds",
        "round",
        "bytes",
        "model_bytes",
    ]
    mean = df.groupby("name")[fields].mean()
    mean.to_csv(root / "means.csv")
    df.groupby("name")[fields].std().to_csv(root / "std.csv")
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.7))
    for ax, key, title in zip(
        axes, ["recall", "f1", "pr_auc"], ["Insider recall", "Insider F1", "PR area"]
    ):
        frame = mean[key].loc[~mean.index.str.endswith("pooled")]
        table = frame.groupby(frame.index.str.split("-").str[0])
        for i, (method, series) in enumerate(table):
            for j, mode in enumerate(["iid", "skew"]):
                value = series[method + "-" + mode]
                bars = ax.bar(
                    i + (j - 0.5) * 0.36,
                    value,
                    0.35,
                    color=["#177c79", "#d17b35"][j],
                    label=mode if i == 0 else None,
                )
                ax.bar_label(bars, fmt="%.2f", fontsize=8)
        ax.set(
            xticks=range(len(table)),
            xticklabels=list(table.groups),
            ylim=(0, 1.18),
            title=title,
        )
    axes[0].legend(ncol=2, loc="upper center", frameon=False)
    save(fig, "partition")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for method, g in df.groupby("name"):
        if method.startswith(("fedavg", "cyclic")):
            rounds = (
                pd.concat(
                    [pd.read_csv(root / str(s) / method / "rounds.csv") for s in g.seed]
                )
                .groupby("round")
                .mean(numeric_only=True)
            )
            for ax, key in zip(axes, ["f1", "pr_auc"]):
                ax.plot(rounds.index, rounds[key], label=method)
    for ax, key in zip(axes, ["Mean F1", "Mean PR area"]):
        ax.set(xlabel="Flower round", ylim=(0, 1.03), title=key)
    axes[1].legend(frameon=False, fontsize=8)
    save(fig, "convergence")
    fig, ax = plt.subplots(figsize=(8, 4))
    volume = mean[mean.bytes > 0].bytes / 1e6
    ax.barh(
        volume.index,
        volume,
        color=["#9881ae" if "fedtree" in k else "#177c79" for k in volume.index],
    )
    ax.set(
        title="Payload per run   •   mean MB",
        xlabel="Teal = Flower arrays     /     Purple = FedTree memory estimate",
    )
    save(fig, "communication")
    for seed, g in df.groupby("seed"):
        fig, axes = plt.subplots(2, 4, figsize=(11, 5))
        curves, ax = plt.subplots(figsize=(7, 5))
        for panel, row in zip(axes.flat, g.itertuples()):
            with np.load(root / str(seed) / row.name / "scores.npz") as d:
                p, r, _ = precision_recall_curve(d["y"], d["p"])
            ax.plot(r, p, label=row.name, lw=1.5)
            m = np.array([[row.tn, row.fp], [row.fn, row.tp]])
            panel.imshow(np.log1p(m), cmap="Blues", vmin=0, vmax=6)
            for (i, j), value in np.ndenumerate(m):
                panel.text(
                    j,
                    i,
                    str(value),
                    ha="center",
                    va="center",
                    color="white" if value > 30 else "#122032",
                )
            panel.set(
                title=row.name,
                xticks=[0, 1],
                yticks=[0, 1],
                xlabel="Predicted",
                ylabel="Actual",
            )
        for panel in list(axes.flat)[len(g) :]:
            panel.axis("off")
        ax.axhline(0.07, ls=":", color="grey")
        ax.legend(fontsize=8, loc="lower left", framealpha=0.85)
        ax.set(
            title=f"Insider detection   /   seed {seed}",
            xlabel="Recall",
            ylabel="Precision",
            xlim=(0, 1.01),
            ylim=(0, 1.03),
        )
        save(fig, f"confusion-{seed}")
        save(curves, f"pr-{seed}")


if __name__ == "__main__":
    main()
