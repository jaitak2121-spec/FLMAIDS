"""Publication figures from verified runs. No individual scores exported."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.unified.audit import PUBLIC, ROOT
from src.unified.learning import CENTRAL, METHODS

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#b2bec8",
        "axes.titleweight": "bold",
        "axes.titlepad": 12,
        "text.color": "#152d43",
        "axes.labelcolor": "#152d43",
        "xtick.color": "#334b5c",
        "ytick.color": "#334b5c",
        "legend.frameon": False,
        "svg.hashsalt": "flmaids",
        "svg.fonttype": "none",
    }
)
MODES = ["iid", "department"]
TITLES = ["Random users · approximate IID", "Whole departments · non-IID"]
COLORS = [
    "#074e78",
    "#9a5500",
    "#56aada",
    "#b95f9e",
    "#d2491f",
    "#007b62",
    "#6251b0",
    "#6f7932",
    "#716760",
    "#111827",
]
MARKS = ["o", "s", "^", "D", "P", "X", "v", ">", "<", "h"]
PAIR = ["#146584", "#c35518"]
LABEL = {"Autoencoder": "Fed. autoencoder", "FedTree": "FedTree*"}


def label(m):
    return LABEL.get(m, m)


def save(fig, key):
    path = PUBLIC / "figures"
    path.mkdir(exist_ok=True)
    fig.savefig(path / f"{key}.png", dpi=300, bbox_inches="tight", pad_inches=0.16)
    vector = ROOT / "vector"
    vector.mkdir(exist_ok=True)
    fig.savefig(vector / f"{key}.svg", metadata={"Date": None}, bbox_inches="tight")
    plt.close(fig)


def panels(title, height=4.8):
    fig, axes = plt.subplots(1, 2, figsize=(12, height))
    fig.subplots_adjust(top=0.81, bottom=0.18, wspace=0.24, left=0.08, right=0.98)
    fig.suptitle(title, fontsize=16, weight="bold", y=1)
    for ax, t in zip(axes, TITLES):
        ax.set_title(t)
        ax.grid(alpha=0.18)
        ax.set_axisbelow(True)
    return fig, axes


def curves(df):
    for kind in ["precision-recall", "roc", "validation"]:
        title = {
            "precision-recall": "Precision and recall on future days",
            "roc": "ROC on future days",
            "validation": "Validation average precision over training",
        }[kind]
        fig, axes = panels(title)
        for mode, ax in zip(MODES, axes):
            for i, m in enumerate(METHODS):
                values = []
                for row in df[
                    (df.method == m) & df["mode"].isin([mode, "pooled"])
                ].itertuples():
                    path = ROOT / str(row.seed) / row.mode / m
                    if kind == "validation":
                        h = pd.read_csv(path / str(row.rate) / "history.csv")
                        grid = h.step.to_numpy() * 100 / h.step.max()
                        values.append(h.val_ap.to_numpy())
                    else:
                        with np.load(path / "predictions.npz") as z:
                            y, p = z["y"], z["p"]
                        if kind == "roc":
                            x, v, _ = roc_curve(y, p)
                            grid = np.geomspace(1e-5, 1, 500)
                        else:
                            v, x, _ = precision_recall_curve(y, p)
                            x, v = x[::-1], v[::-1]
                            grid = np.linspace(0, 1, 501)
                        values.append(np.interp(grid, x, v))
                ax.plot(
                    grid,
                    np.mean(values, axis=0),
                    color=COLORS[i],
                    lw=1.65,
                    ls=["-", "--", "-.", ":"][i % 4],
                    marker=MARKS[i],
                    markevery=max(1, len(grid) // 7),
                    ms=3.7,
                    label=label(m),
                )
            if kind == "roc":
                ax.set(
                    xscale="log",
                    xlabel="False positive rate · log scale",
                    ylabel="True positive rate",
                    xlim=(1e-5, 1),
                    ylim=(-0.02, 1.03),
                )
                ax.plot(grid, grid, color="grey", lw=0.7, ls=":")
            elif kind == "validation":
                ax.set(
                    xlabel="Completed budget (%)",
                    ylabel="Mean AP · log scale",
                    yscale="log",
                    xlim=(0, 101),
                    ylim=(0.002, 1.05),
                )
            else:
                ax.axhline(y.mean(), color="grey", ls=":", lw=0.9)
                ax.set(
                    xlabel="Recall",
                    ylabel="Precision",
                    xlim=(-0.01, 1.01),
                    ylim=(-0.02, 1.04),
                )
        fig.legend(
            *axes[0].get_legend_handles_labels(),
            loc="upper center",
            bbox_to_anchor=(0.52, 0.055),
            ncol=5,
            fontsize=9,
        )
        save(fig, kind)


def paired(df, fields, key, title, units, scale=1.0, federated=False):
    names = [m for m in METHODS if not federated or m not in CENTRAL]
    fig, axes = plt.subplots(
        1, len(fields), figsize=(11, 5.3), sharey=True, squeeze=False
    )
    fig.subplots_adjust(top=0.86, left=0.19, right=0.96, bottom=0.16, wspace=0.17)
    fig.suptitle(title, weight="bold", fontsize=16)
    for ax, field, xlabel in zip(axes[0], fields, units):
        for j, mode in enumerate(MODES + ["pooled"]):
            stats = (
                df[df["mode"] == mode].groupby("method")[field].agg(["mean", "std"])
                / scale
            )
            methods = [m for m in names if m in stats.index]
            if not methods:
                continue
            y = np.array([names.index(m) for m in methods]) + [-0.15, 0.15, 0][j]
            a = stats.loc[methods]
            ax.errorbar(
                a["mean"],
                y,
                xerr=a["std"],
                fmt=["o", "s", "D"][j],
                color=(PAIR + ["#303846"])[j],
                capsize=3,
                ms=6,
                label=["IID", "Department", "Centralized"][j],
            )
            if len(fields) == 1:
                for yy, avg, sd in zip(y, a["mean"], a["std"]):
                    ax.annotate(
                        f"{avg:.2f}",
                        (avg + sd, yy),
                        xytext=(7, 0),
                        textcoords="offset points",
                        va="center",
                        fontsize=8,
                    )
        ax.set(
            yticks=range(len(names)),
            yticklabels=[label(m) for m in names],
            xlabel=xlabel,
        )
        ax.grid(axis="x", alpha=0.24)
        ax.set_axisbelow(True)
        ax.set_xlim(left=min(0, ax.get_xlim()[0]), right=ax.get_xlim()[1] * 1.13)
    axes[0, 0].invert_yaxis()
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", ncol=3)
    save(fig, key)


def matrices(df):
    for scenario in [True, False]:
        title = (
            "Recall by scenario · mean over seeds"
            if scenario
            else "Confusion matrices · mean days per seed"
        )
        fig, axes = panels(title, 6.3)
        fig.subplots_adjust(left=0.16, right=0.99, wspace=0.47, bottom=0.08, top=0.85)
        for mode, ax in zip(MODES, axes):
            avg = (
                df[df["mode"].isin([mode, "pooled"])]
                .groupby("method")
                .mean(numeric_only=True)
                .loc[METHODS]
            )
            fields = (
                ["recall1", "recall2", "recall3"]
                if scenario
                else ["tn", "fp", "fn", "tp"]
            )
            cols = (
                [f"S{i} · {int(avg.iloc[0][f'n{i}'])} days" for i in range(1, 4)]
                if scenario
                else ["TN", "FP", "FN", "TP"]
            )
            mat = avg[fields].to_numpy()
            intensity = mat if scenario else mat / np.maximum(1, mat.max(0))
            ax.grid(False)
            ax.imshow(intensity, aspect="auto", vmin=0, vmax=1, cmap="Blues")
            ax.set(
                xticks=range(len(cols)),
                xticklabels=cols,
                yticks=range(len(METHODS)),
                yticklabels=list(map(label, METHODS)),
            )
            ax.tick_params(length=0, pad=6, labelsize=9)
            ax.xaxis.tick_top()
            for (i, j), v in np.ndenumerate(mat):
                ax.text(
                    j,
                    i,
                    f"{v:.1%}" if scenario else f"{v:,.1f}",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color="white" if intensity[i, j] > 0.57 else "#102639",
                )
        save(fig, "scenarios" if scenario else "confusion")


def tradeoff(df):
    fig, axes = panels("Federated detection versus payload")
    for mode, ax in zip(MODES, axes):
        for i, m in enumerate(METHODS):
            if m in CENTRAL:
                continue
            a = df[(df.method == m) & (df["mode"] == mode)]
            ax.errorbar(
                a.bytes.mean() / 1e6,
                a.f1.mean(),
                xerr=a.bytes.std() / 1e6,
                yerr=a.f1.std(),
                fmt=MARKS[i],
                color=COLORS[i],
                ms=8,
                capsize=3,
                alpha=0.88,
                label=label(m),
            )
        ax.set(
            xscale="log",
            xlabel="Payload (MB) · log scale",
            ylabel="Mean F1",
            xlim=(0.24, 10),
            ylim=(-0.015, 0.68),
        )
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper center",
        bbox_to_anchor=(0.5, 0.05),
        ncol=4,
        fontsize=9,
    )
    save(fig, "tradeoff")


def main():
    df = pd.read_csv(PUBLIC / "runs.csv")
    curves(df)
    paired(
        df,
        ["recall", "f1", "pr_auc"],
        "distribution",
        "Detection across client assignments",
        ["Recall", "F1", "PR-AUC"],
    )
    paired(
        df,
        ["bytes"],
        "communication",
        "Model payload per fit · FedTree uses a proxy",
        ["MB"],
        1e6,
        True,
    )
    paired(
        df, ["seconds"], "time", "Training time on one CPU thread per fit", ["Seconds"]
    )
    paired(df, ["model_bytes"], "size", "Saved model size", ["kB"], 1000)
    matrices(df)
    tradeoff(df)


if __name__ == "__main__":
    main()
