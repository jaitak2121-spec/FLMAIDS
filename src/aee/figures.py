"""Independent benchmark panels for the two tree budgets."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.aee.study import BAG, CYCLE, PRIVATE, REPORT
from src.unified.assigned import mean_curve


def save(fig, key):
    for ext in ["png", "svg", "pdf"]:
        fig.savefig(REPORT / f"{key}.{ext}", dpi=300)
    plt.close(fig)


def plot():
    plt.rcParams.update(
        {
            "axes.titleweight": "bold",
            "font.size": 10,
            "legend.fontsize": 8,
            "pdf.fonttype": 42,
        }
    )
    runs = pd.read_csv(REPORT / "runs.csv")
    levels = pd.read_csv(REPORT / "tiers.csv")
    history = pd.read_csv(REPORT / "validation.csv")
    for n in [56, 210]:
        df = runs[runs.trees == n]
        fig, ((pr, roc), (val, bar)) = plt.subplots(
            2, 2, figsize=(13.5, 9.8), layout="constrained"
        )
        fig.suptitle(
            f"CERT r4.2   /   Seven organizational clients   /   {n} trees per model",
            weight="bold",
        )
        for i, m in enumerate(["XGBoost", BAG, CYCLE]):
            d = df[df.method == m]
            name = m + (" + AEE" if i else " (central)")
            pc, rc = [], []
            for seed in d.seed:
                with np.load(PRIVATE / str(seed) / m / f"test-{n}.npz") as z:
                    p, y = z["p"], z["y"]
                a, b, _ = precision_recall_curve(y, p)
                pc.append((b[::-1], a[::-1]))
                rc.append(roc_curve(y, p)[:2])
            for ax, lines, key, metric in [
                (pr, pc, "pr_auc", "PR-AUC"),
                (roc, rc, "roc_auc", "ROC-AUC"),
            ]:
                ax.plot(
                    *mean_curve(lines),
                    ls="-" if i else "--",
                    color=f"C{i}",
                    lw=2,
                    label=f"{name} ({metric}={d[key].mean():.3f})",
                )
            if i:
                h = (
                    history[(history.method == m) & (history.trees <= n)]
                    .groupby("trees")
                    .val_pr_auc.mean()
                )
                val.plot(
                    h.index,
                    h,
                    color=f"C{i}",
                    marker="o" if i == 1 else None,
                    ms=3,
                    label=f"{m} · {n // 7 if i == 1 else n} "
                    + ("rounds" if i == 1 else "steps"),
                )
            else:
                val.axhline(
                    d.val_pr_auc.mean(),
                    ls="--",
                    color="black",
                    label="Centralized XGBoost",
                )
            for k in range(1, 4):
                bar.bar(
                    i + (k - 2) * 0.24,
                    d[f"recall{k}"].mean(),
                    0.235,
                    color=f"C{k - 1}",
                    label=f"Scenario {k}" if not i else None,
                )
        pr.set(
            title="Test precision–recall curve",
            xlabel="Recall (malicious user-days caught)",
            ylabel="Precision",
        )
        roc.set(
            title="Test ROC curve",
            xlabel="False positive rate",
            ylabel="True positive rate",
            xlim=(0, 0.25),
        )
        val.set(
            title="Federated convergence",
            xlabel="Cumulative trees  ·  7 per bagging round, 1 per cyclic step",
            ylabel="Validation PR-AUC",
            ylim=(0, 1.1),
        )
        bar.set(
            title="Recall by CERT insider scenario",
            ylabel="Test recall",
            ylim=(0, 1.16),
        )
        bar.set_xticks(
            range(3), ["Centralized XGBoost", "Bagging + AEE", "Cyclic + AEE"]
        )
        for ax in fig.axes:
            ax.set_axisbelow(True)
            ax.grid(alpha=0.22)
            if ax == bar:
                ax.legend(ncol=3, loc="upper center")
            else:
                ax.legend(loc="best")
        save(fig, f"detection-{n}")
        fig, (a, b) = plt.subplots(1, 2, figsize=(14, 5.5), layout="constrained")
        fig.suptitle(
            f"Four-tier AEE   /   {n} trees   /   Three user splits", weight="bold"
        )
        for j, (method, label) in enumerate(
            [(BAG, 0), (BAG, 1), (CYCLE, 0), (CYCLE, 1)]
        ):
            part = levels[
                (levels.method == method)
                & (levels.label == label)
                & (levels.trees == n)
            ][["T1", "T2", "T3", "T4"]]
            pct = part.div(part.sum(axis=1), axis=0).mean() * 100
            a.bar(
                np.arange(4) + (j - 1.5) * 0.2,
                pct,
                0.195,
                color=["#4c78a8", "#dc5050", "#69ada8", "#f28e2b"][j],
                label=("Bagging" if j < 2 else "Cyclic")
                + (" · malicious" if label else " · benign"),
            )
        a.set_xticks(
            range(4),
            [
                "T1 · AES-128\nAllow",
                "T2 · AES-256\nMonitor",
                "T3 · Dual + HMAC\nStep-up tier",
                "T4 · Revoke\nDeny",
            ],
        )
        a.set(
            title="AEE policy allocation by true class",
            ylabel="Share of simulated requests (%)",
            ylim=(0, 124),
        )
        a.legend(ncol=2, loc="upper center")
        fl = df[df.method != "XGBoost"]
        times = (
            np.array(
                [
                    fl.light_us.mean(),
                    fl[fl.method == BAG].adaptive_us.mean(),
                    fl[fl.method == CYCLE].adaptive_us.mean(),
                    fl.static_us.mean(),
                ]
            )
            / 1000
        )
        rect = b.bar(
            range(4),
            times,
            color=["#94c4df", "#329433", "#247bb6", "#c43232"],
            width=0.65,
        )
        b.bar_label(rect, fmt="%.4f ms", padding=6, fontsize=9)
        b.set_xticks(
            range(4),
            [
                "Static light\nAES-128",
                "Bagging\n+ AEE",
                "Cyclic\n+ AEE",
                "Static heavy\nDual + HMAC",
            ],
        )
        b.set(
            title="Adaptive and static encryption on admitted requests",
            ylabel="Mean time per 4 KiB request (ms)",
            ylim=(0, 1.2 * times.max()),
        )
        for ax in (a, b):
            ax.set_axisbelow(True)
            ax.grid(axis="y", alpha=0.24)
        save(fig, f"policy-{n}")


if __name__ == "__main__":
    plot()
