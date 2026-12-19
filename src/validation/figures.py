"""Render measured data only. Training and operational timing are separate."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.unified.assigned import mean_curve
from src.validation.bench import BAG, CYC, FRAME, METHODS, PUB, XGB
from src.validation.stats import path, read

OUT = PUB / "figures"
OUT.mkdir(exist_ok=True)
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.grid": True,
        "grid.alpha": 0.2,
        "axes.axisbelow": True,
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
        "path.simplify_threshold": 0.04,
    }
)
colors = ["#224469", "#59718e", "#b26b00", "#9b4671", "#5f53a5", "#00786b"]
names = ["XGBoost", "MLP", "FedAvg", "FedProx", "Cyclic", "Bagging"]
d = read("primary/runs")
a = d[d["mode"] != "iid"]


def fig(n=1, rows=1, w=6, h=3.7):
    return plt.subplots(rows, n, figsize=(w * n, h * rows), layout="constrained")[1]


def save(name):
    for ext in ("png", "svg", "pdf"):
        plt.savefig(OUT / (name + "." + ext), dpi=300)
    plt.close()


def stats(frame, col):
    return frame.groupby("method")[col].agg(["mean", "std"]).reindex(METHODS)


def dot(ax, col, title, unit, mul=1):
    s = stats(a, col) * mul
    for i, (m, sd) in enumerate(s.values):
        ax.errorbar(m, i, xerr=sd, fmt="o", color=colors[i], capsize=4)
        ax.text(
            m + sd + 0.023 * (s["mean"].max() - s["mean"].min()),
            i,
            f"{m:.3f}" if mul != 0.001 else f"{m:.1f}",
            va="center",
            fontsize=9,
        )
    ax.set(yticks=range(6), yticklabels=names, xlabel=unit)
    ax.set_title(title, pad=10)
    ax.margins(x=0.20, y=0.12)
    ax.invert_yaxis()
    if col == "accuracy":
        ax.set_xlim(91.5, 101.6)
        ax.set_xticks([92, 94, 96, 98, 100])
        ax.axvline(83785 / 840.29, ls=":", color="gray")
        ax.text(
            0.01,
            0.02,
            "Dotted line = always benign",
            transform=ax.transAxes,
            fontsize=8,
        )


def groups(ax, frame, key, cols, labels, title, unit, order):
    x = np.arange(len(order))
    for i, (c, l) in enumerate(zip(cols, labels)):
        s = frame.groupby(key)[c].agg(["mean", "std"]).reindex(order)
        ax.bar(
            x + (i - (len(cols) - 1) / 2) * 0.8 / len(cols),
            s["mean"],
            0.76 / len(cols),
            yerr=s["std"],
            capsize=2,
            color=colors[[0, 5, 2, 4][i]],
            label=l,
        )
    ax.set(
        xticks=x,
        xticklabels=[names[METHODS.index(v)] if v in METHODS else v for v in order],
        ylabel=unit,
        title=title,
    )
    ax.legend(
        ncol=len(cols),
        loc="lower left",
        bbox_to_anchor=(0, 1.10),
        frameon=False,
        fontsize=9,
    )


def main():
    spec = [
        ("accuracy", "Test accuracy", "Correct account-days (%)", 100),
        ("seconds", "Training time", "Elapsed seconds", 1),
        ("payload", "Model traffic", "Upload + download (MB)", 1e-6),
        ("model_bytes", "Final model", "Serialized size (kB)", 0.001),
    ]
    for s in spec:
        dot(fig(), *s)
        save(s[0])
    for ax, s in zip(fig(2), spec):
        dot(ax, *s)
    save("supervisor")
    ax = fig(w=8, h=4.6)
    t, u = stats(a, "seconds"), stats(a, "accuracy") * 100
    for i, (x, y) in enumerate(zip(t.values, u.values)):
        ax.errorbar(
            x[0],
            y[0],
            xerr=x[1],
            yerr=y[1],
            color=colors[i],
            fmt="o",
            capsize=4,
            label=names[i],
        )
    best = -np.inf
    for m in t.sort_values("mean").index:
        if u.loc[m, "mean"] > best:
            best = u.loc[m, "mean"]
            ax.scatter(
                t.loc[m, "mean"], best, s=145, facecolors="none", edgecolors="black"
            )
    ax.set(
        xlabel="Training time (s)",
        ylabel="Test accuracy (%)",
        title="Accuracy and time   /   rings mark nondominated means",
    )
    ax.legend(ncol=2, loc="lower right")
    save("pareto")
    e = read("eligibility")
    for tag, cols, labels, title in [
        (
            "classification",
            ["precision", "recall", "f1"],
            ["Precision", "Recall", "F1"],
            "Malicious account-days",
        ),
        (
            "scenarios",
            ["recall1", "recall2", "recall3"],
            ["Scenario 1 (16)", "Scenario 2 (226)", "Scenario 3 (2)"],
            "Recall by scenario",
        ),
    ]:
        groups(fig(w=8), a, "method", cols, labels, title, "Score", METHODS)
        save(tag)
    groups(
        fig(w=8),
        e[e.method == BAG],
        "stage",
        ["precision", "recall", "f1", "false_deny"],
        ["Precision", "Recall", "F1", "False denial"],
        "Bagging with incremental policy stages",
        "Fraction",
        ["detector", "eligibility", "access", "secured"],
    )
    save("ablation")
    groups(
        fig(w=8),
        e[e.stage == "secured"],
        "method",
        ["accuracy", "block_rate", "f1"],
        ["Accuracy", "Malicious denial", "F1"],
        "MAIDS adaptation and FLMAIDS with identical proxy policy",
        "Fraction",
        [XGB, CYC, BAG],
    )
    save("adaptation")
    q = (
        d[d["mode"] != "pooled"]
        .pivot(index=["seed", "method"], columns="mode", values="f1")
        .reset_index()
    )
    groups(
        fig(w=7),
        q,
        "method",
        ["iid", "department"],
        ["User random", "Department"],
        "Partition sensitivity",
        "Test F1",
        METHODS[2:],
    )
    save("partition")
    groups(
        fig(),
        a,
        "method",
        ["setup_s", "client_s", "aggregate_s", "encode_s"],
        ["Setup", "Fit sum", "Server", "Encode"],
        "Training components   /   overlapping work",
        "Seconds",
        [XGB, CYC, BAG],
    )
    save("breakdown")
    q = pd.concat([d[d.method == BAG], read("scale/runs")])
    for ax, c, l in zip(
        fig(2, 2, w=4.6, h=3).flat,
        ["accuracy", "seconds", "f1", "payload"],
        ["Accuracy (%)", "Training (s)", "F1", "Payload (MB)"],
    ):
        for mode, color in zip(["iid", "department"], colors[4:]):
            s = q[q["mode"] == mode].groupby("clients")[c].agg(["mean", "std"]) * {
                "accuracy": 100,
                "payload": 1e-6,
            }.get(c, 1)
            ax.errorbar(
                s.index,
                s["mean"],
                yerr=s["std"],
                label=mode,
                color=color,
                marker="o",
                capsize=3,
            )
        ax.set(xticks=s.index, xlabel="Clients", title=l)
        if c == "seconds":
            ax.legend()
    save("scale")
    for ax, m in zip(fig(3, 2, w=3.1, h=2.7).flat, METHODS):
        cm = a[a.method == m][["tn", "fp", "fn", "tp"]].mean().values.reshape(2, 2)
        z = cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(z, cmap="Blues", vmin=0, vmax=1)
        ax.grid(False)
        for (i, j), v in np.ndenumerate(cm):
            ax.text(
                j,
                i,
                f"{v:,.1f}",
                ha="center",
                va="center",
                color="white" if z[i, j] > 0.5 else "black",
            )
        ax.set(
            xticks=[0, 1],
            yticks=[0, 1],
            xticklabels=["Benign", "Threat"],
            yticklabels=["Benign", "Threat"],
            xlabel="Predicted",
            ylabel="Actual",
            title=m,
        )
    save("confusion")
    f = pd.read_parquet(FRAME)
    y = f[f.date.ge("2011-01-01")].scenario.to_numpy()
    assert list(np.bincount(y)) == [83785, 16, 226, 2]
    for roc in (False, True):
        ax = fig(w=7, h=4.8)
        for m, c in zip(METHODS, colors):
            lines = []
            g = a[a.method == m]
            for r in g.itertuples():
                p = np.load(path(r))
                if roc:
                    x, z, _ = roc_curve(y > 0, p)
                else:
                    z, x, _ = precision_recall_curve(y > 0, p, drop_intermediate=True)
                    z, x = z[::-1], x[::-1]
                lines.append((x, z))
            area = g["roc_auc" if roc else "pr_auc"].mean()
            ax.plot(*mean_curve(lines), color=c, label=f"{m}  {area:.3f}")
        ax.set(
            xlabel="False positive rate" if roc else "Recall",
            ylabel="Recall" if roc else "Precision",
            title="Test ROC   /   full AUC"
            if roc
            else "Test precision–recall   /   trapezoidal area",
            xlim=(0, 0.25 if roc else 1),
            ylim=(-0.01, 1.02),
        )
        ax.legend(loc="lower right" if roc else "center left", fontsize=9)
        save("roc" if roc else "pr")
    h = read("primary/convergence")
    for ax, ms, label in zip(
        fig(3, w=4.2), [METHODS[2:4], [BAG], [CYC]], ["Round", "Round", "Step"]
    ):
        for m in ms:
            s = (
                h[(h.method == m) & (h["mode"] == "department")]
                .groupby("step")
                .val_ap.agg(["mean", "std"])
            )
            ax.errorbar(
                s.index,
                s["mean"],
                yerr=s["std"],
                color=colors[METHODS.index(m)],
                marker=".",
                label=m,
            )
        ax.set(xlabel=label, ylabel="Validation AP")
        ax.legend()
    save("convergence")
    groups(
        fig(w=7),
        a,
        "method",
        ["accuracy", "precision", "recall", "f1"],
        ["Accuracy", "Precision", "Recall", "F1"],
        "Five department clients   /   120 trees",
        "Score",
        [BAG, CYC],
    )
    save("trees")
    tls = read("tls")
    groups(
        fig(w=7),
        tls[tls.method == BAG],
        "group",
        ["handshake_us", "echo_us", "total_us"],
        ["Handshake", "Model echo", "Total"],
        "Bagging model   /   TLS 1.3 loopback",
        "Microseconds",
        ["x25519", "X25519MLKEM768"],
    )
    save("security")
    q = pd.concat([a, read("repeat/runs")])
    for ax, c in zip(fig(2, w=5), ["accuracy", "f1"]):
        for m, color in zip([BAG, CYC], colors[5:3:-1]):
            s = q[(q.method == m) & (q["mode"] == "department")].sort_values("seed")
            ax.plot(s.seed.astype(str), s[c], marker="o", label=m, color=color)
        ax.set(title=c.upper(), xlabel="Assignment seed")
        ax.legend(fontsize=8)
    save("seeds")


if __name__ == "__main__":
    main()
