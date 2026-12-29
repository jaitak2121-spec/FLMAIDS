"""Vector and 300-dpi comparisons for the matched experiments."""

import numpy as np
import pandas as pd

from src.application.final_report import METHODS
from src.application.report import COLORS, MODES, OUT, plt, save
from src.departments.generate import PROFILES


def draw(data, sec, sites):
    plt.rcParams.update(
        {
            "font.size": 9,
            "axes.titleweight": "bold",
            "pdf.fonttype": 42,
            "axes.titlepad": 8,
        }
    )
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.5), layout="constrained")
    for ax, (study, d) in zip(axes[0], data.items(), strict=True):
        for j, m in enumerate(METHODS):
            s = (
                d[d.method == m][["balanced_accuracy", "precision", "recall", "f1"]]
                * 100
            )
            ax.bar(
                np.arange(4) + 0.36 * (j - 0.5),
                s.mean(),
                width=0.36,
                color=COLORS[j],
                label=m[6:],
                yerr=s.std(),
                capsize=3,
            )
        ax.set_xticks(range(4), ["Balanced acc.", "Precision", "Recall", "F1"])
        ax.set(
            title="CERT r4.2  /  900 trees"
            if study == "CERT"
            else "Independent clients  /  240 trees",
            ylabel="Test score (%)",
            ylim=(0, 125),
            yticks=range(0, 101, 20),
        )
        ax.legend(ncol=2, frameon=False, loc="upper right")
    for ax, k, title, unit in zip(
        axes[1],
        ["train_s", "payload_mb"],
        ["Offline training", "Training communication"],
        ["Seconds", "Serialized MB"],
        strict=True,
    ):
        for j, m in enumerate(METHODS):
            for i, (_, d) in enumerate(data.items()):
                s = d.loc[d.method == m, k]
                ax.bar(
                    i + 0.36 * (j - 0.5),
                    s.mean(),
                    width=0.36,
                    yerr=s.std(),
                    capsize=3,
                    color=COLORS[j],
                )
                ax.text(
                    i + 0.36 * (j - 0.5),
                    s.mean() + s.std(),
                    f"{s.mean():.2f}",
                    va="bottom",
                    ha="center",
                )
        ax.set_xticks([0, 1], ["CERT", "Independent clients"])
        ax.set(title=title, ylabel=unit, ylim=(0, ax.get_ylim()[1] * 1.13))
    save(fig, "comparison")
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4), layout="constrained")
    for row, (name, d) in zip(axes, data.items(), strict=True):
        points = pd.read_csv(
            OUT / ("cert_curves.csv" if name == "CERT" else "curves.csv")
        )
        for ax, curve, metric in zip(
            row, ["PR", "ROC"], ["pr_auc", "roc_auc"], strict=True
        ):
            for j, m in enumerate(METHODS):
                area = d[d.method == m][metric].mean()
                for i, (seed, g) in enumerate(
                    points[(points.method == m) & (points.curve == curve)].groupby(
                        "seed"
                    )
                ):
                    expected = d[(d.seed == seed) & (d.method == m)][metric].item()
                    np.testing.assert_allclose(
                        abs(np.trapezoid(g.y, g.x)), expected, atol=1e-10, rtol=0
                    )
                    ax.plot(
                        g.x,
                        g.y,
                        alpha=0.6,
                        lw=1.05,
                        color=COLORS[j],
                        label=f"{m[6:]}  {area:.6f}" if i == 0 else None,
                    )
            pr = curve == "PR"
            ax.set(
                title=name + "  /  " + ("Precision–recall" if pr else "ROC"),
                xlabel="Recall" if pr else "False positive rate",
                ylabel="Precision" if pr else "True positive rate",
                xlim=(0, 1 if pr else 0.25),
                ylim=(0, 1.035),
            )
            ax.legend(fontsize=8, loc="lower left" if pr else "lower right")
    save(fig, "curves")
    d = pd.read_csv(OUT / "departments.csv")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.3), layout="constrained")
    for ax, key in zip(axes, ["precision", "recall", "f1"], strict=True):
        for j, m in enumerate(METHODS):
            g = d[d.method == m].groupby("site")[key]
            ax.barh(
                np.arange(5) + 0.36 * (j - 0.5),
                100 * g.mean().loc[list(PROFILES)],
                xerr=100 * g.std().loc[list(PROFILES)],
                height=0.36,
                capsize=2,
                color=COLORS[j],
                label=m[6:],
            )
        ax.set_yticks(range(5), list(PROFILES))
        ax.set(
            title=key.title(),
            xlabel="Test score (%)",
            xlim=(0, 110),
            ylim=(5.35, -0.55),
        )
        ax.legend(loc="lower left", frameon=False, ncol=2, fontsize=8)
    save(fig, "clients")
    fig, axes = plt.subplots(2, 5, figsize=(11, 4.5), layout="constrained")
    for j, m in enumerate(METHODS):
        for i, site in enumerate(PROFILES):
            ax = axes[j, i]
            r = sites[(sites.method == m) & (sites.site == site)].iloc[0]
            z = np.array([[r.tn, r.fp], [r.fn, r.tp]])
            rate = z / z.sum(axis=1, keepdims=True)
            ax.imshow(rate, cmap="Blues" if j == 0 else "Oranges", vmin=0, vmax=1)
            for a, b in np.ndindex(2, 2):
                ax.text(
                    b,
                    a,
                    f"{z[a, b]:,.1f}\n{100 * rate[a, b]:.2f}%",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="white" if rate[a, b] > 0.58 else "#122234",
                )
            ax.set_xticks([0, 1], ["Benign", "Malicious"] if j else ["", ""])
            ax.set_yticks([0, 1], ["Benign", "Malicious"] if i == 0 else ["", ""])
            if not j:
                ax.set_title(site)
            if not i:
                ax.set_ylabel(m[6:] + "  /  Actual")
            ax.tick_params(length=0)
    fig.supxlabel("Predicted class", fontsize=10)
    fig.savefig(OUT / "confusion.png", dpi=300)
    fig.savefig(OUT / "confusion.pdf", metadata={"CreationDate": None})
    plt.close(fig)
    imp = (
        pd.read_csv(OUT / "importance.csv")
        .groupby(["method", "seed", "group"])
        .mean(numeric_only=True)
        .reset_index()
    )
    order = imp.groupby("group")["drop"].mean().sort_values().index
    fig, axes = plt.subplots(1, 2, figsize=(10.8, 4.1), layout="constrained")
    for j, m in enumerate(METHODS):
        g = imp[imp.method == m].groupby("group")["drop"]
        axes[0].barh(
            np.arange(len(order)) + 0.36 * (j - 0.5),
            g.mean()[order],
            xerr=g.std()[order],
            height=0.36,
            capsize=2,
            color=COLORS[j],
            label=m[6:],
        )
    axes[0].set_yticks(range(len(order)), order)
    axes[0].set(title="Validation permutation importance", xlabel="Decrease in PR-AUC")
    axes[0].axvline(0, color="#334455", lw=0.7)
    err = pd.read_csv(OUT / "errors.csv")
    for j, m in enumerate(METHODS):
        e = err[err.method == m]
        vals = []
        for field in ["stage", "scenario"]:
            z = e.groupby(["seed", field])[["positive", "caught"]].sum()
            vals.append((z.caught / z.positive).unstack())
        y = pd.concat(vals, axis=1)[["first", "continued", 1, 2, 3]] * 100
        axes[1].bar(
            np.arange(5) + 0.36 * (j - 0.5),
            y.mean(),
            width=0.36,
            yerr=y.std(),
            capsize=2,
            color=COLORS[j],
            label=m[6:],
        )
    axes[1].axvline(1.5, lw=0.8, color="gray", ls="--")
    axes[1].set_xticks(range(5), ["First", "Later", "Copy", "Mail", "Admin"])
    axes[1].set(title="Positive days caught", ylabel="Recall (%)", ylim=(0, 100))
    axes[1].legend(frameon=False, ncol=2)
    save(fig, "diagnostics")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4), layout="constrained")
    for ax, k, scale, title, unit in zip(
        axes,
        ["overhead_bytes", "fl_s", "access_us"],
        [1e6, 1, 1],
        ["Above model payload", "Training and delivery", "Employee gate"],
        ["MB per run", "Seconds per run", "µs per active day"],
        strict=True,
    ):
        g = sec.groupby("mode")[k]
        ax.bar(
            range(7),
            g.mean()[MODES] / scale,
            yerr=g.std()[MODES] / scale,
            capsize=2,
            color=[
                "#818d99",
                "#586570",
                "#bd5518",
                "#165994",
                "#72517c",
                "#187153",
                "#339b92",
            ],
        )
        ax.set_xticks(
            range(7),
            [
                "Classical",
                "Lattice",
                "Fresh",
                "PSK",
                "Adaptive",
                "Persistent",
                "Reconnect",
            ],
            rotation=37,
            ha="right",
        )
        ax.set(title=title, ylabel=unit)
    save(fig, "transport")
