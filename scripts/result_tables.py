"""Build the review tables and additional figures using aggregate data only."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.paper.stats import estimate

BASE = Path("docs/paper")
ROOT = Path("results")
STUDY = ROOT / "12_paper_ready_results"
CHART = ROOT / "02_centralized_and_federated_models"
PRIMITIVE = ROOT / "05_cryptographic_benchmarks"
TRANSPORT = ROOT / "06_security_comparison"
ORDER = ["Central", "Cyclic", "Bagging", "Selected"]
ARMS = ["S0", "S1", "S2", "A1", "A2", "A3", "B1", "B2"]
LABEL = ["Central · 120", "Cyclic · 120", "Bagging · 120", "Bagging · 90"]
COLORS = ["#3B536C", "#C05730", "#3265B4", "#007C71"]


def export(fig, name, title, note):
    fig.suptitle(title, x=0.06, y=0.97, ha="left", fontsize=14, weight="bold")
    fig.text(0.06, 0.032, note, fontsize=8)
    fig.tight_layout(rect=(0.02, 0.09, 0.98, 0.91))
    for ext in ["pdf", "png"]:
        fig.savefig(
            name.with_suffix("." + ext),
            dpi=320,
            metadata={"CreationDate": None} if ext == "pdf" else {},
        )
    plt.close(fig)


def tables():
    m = pd.read_csv(BASE / "models.csv").query("window=='full'")
    s = pd.read_csv(BASE / "transport.csv")
    a = pd.read_csv(BASE / "access.csv").groupby("policy").mean(numeric_only=True)
    z = pd.read_csv(BASE / "summary.csv")
    for source, key, names, fields, title in [
        (
            m,
            "name",
            ORDER,
            "features trees rounds accuracy balanced precision recall f1 pr_auc ap roc_auc fpr tn fp fn tp seconds infer_ms rss_mb model_bytes payload",
            "models",
        ),
        (
            s,
            "arm",
            ARMS,
            "seconds wire_bytes extra_bytes full_ms resumed_ms write_ms read_ms cpu_pct rss_mb full_n resumed_n accuracy balanced precision recall f1",
            "security",
        ),
    ]:
        data = source.groupby(key)[fields.split()].mean().loc[names]
        data.insert(0, "seeds", source.groupby(key).size())
        assert data.seeds.eq(10).all()
        for item, row in data.iterrows():
            for field in fields.split():
                raw = source.loc[source[key] == item, field]
                assert raw.isna().all() or raw.count() == 10
                assert np.isclose(row[field], raw.mean(), equal_nan=True)
                check = z[
                    (z.layer == ("models" if title == "models" else "transport"))
                    & (z.group == item)
                    & (z.metric == field)
                ]
                if not check.empty:
                    np.testing.assert_allclose(
                        check.iloc[0]["mean"], row[field], atol=1e-12
                    )
        if title == "security":
            data["matched_policy"] = ["", "", "", "", "E5", "E5", "E6", "E6"]
            for k in ("mean_us", "tp", "fp", "benign_challenges"):
                data["employee_" + k] = data.matched_policy.map(a[k])
        data.to_csv(STUDY / (title + ".csv"))
    fig, ax = plt.subplots(figsize=(7.6, 4.25))
    for key, label, color in zip(ORDER, LABEL, COLORS, strict=True):
        g = m[m.name == key]
        ax.scatter(g.seconds, g.balanced * 100, s=18, color=color, alpha=0.37)
        ax.errorbar(
            g.seconds.mean(),
            g.balanced.mean() * 100,
            xerr=g.seconds.std(),
            yerr=g.balanced.std() * 100,
            fmt="D",
            color=color,
            label=label,
            capsize=4,
        )
    ax.legend(loc="lower left", ncol=2)
    ax.set(
        xlabel="Fit and aggregation (s)",
        ylabel="Test balanced accuracy (%)",
        ylim=(44, 105),
    )
    ax.grid(alpha=0.22)
    export(
        fig,
        CHART / "time_quality",
        "Detection versus training cost",
        "Ten seeds per control. Diamonds show mean ± SD on both axes. The pooled control repeats the same scores.",
    )
    return m


def crypto():
    c = pd.read_csv(BASE / "components.csv")
    methods = [
        ("AES-256-GCM", "encrypt", "decrypt"),
        ("X25519", "exchange", None),
        ("ML-KEM-768", "encap", "decap"),
        ("ML-DSA-65", "sign", "verify"),
    ]
    rows = []
    fig, axes = plt.subplots(1, 4, figsize=(9.2, 3.7))
    for ax, (method, *ops), color in zip(axes, methods, COLORS, strict=True):
        subset = c[c.method == method]
        assert (
            len(subset) == 300 and subset.groupby("seed").trial.nunique().eq(30).all()
        )
        for i, k in enumerate(filter(None, ops)):
            values = subset.groupby("seed")[k + "_us"].mean()
            stats = estimate(values)
            rows.append({"algorithm": method, "operation": k, **stats})
            ax.scatter(
                i + np.linspace(-0.09, 0.09, 10), values, color=color, alpha=0.35, s=16
            )
            ax.errorbar(
                i, stats["mean"], yerr=stats["sd"], fmt="D", color=color, capsize=4
            )
        ticks = [op.title() for op in ops if op]
        ax.set_xticks(range(len(ticks)), ticks)
        ax.set(
            xlim=(-0.48, len(ticks) - 0.52),
            ylim=(0, ax.get_ylim()[1] * 1.12),
            title=method,
            ylabel="Time (µs)",
        )
        ax.grid(axis="y", alpha=0.2)
    export(
        fig,
        PRIMITIVE / "algorithms",
        "Cryptographic operations on the study host",
        "Separate scales. Diamonds show mean ± SD over ten seed means, each based on 30 samples after warm-up.",
    )
    pd.DataFrame(rows).to_csv(PRIMITIVE / "operation_us.csv", index=False)


def curves(models):
    data = pd.read_csv(CHART / "curves.csv")
    for chart, metric, x, y in [
        ("PR", "pr_auc", "Recall", "Precision"),
        ("ROC", "roc_auc", "False positive rate", "True positive rate"),
    ]:
        fig, axes = plt.subplots(1, 2, figsize=(9.1, 4.45))
        for name, label, color in zip(ORDER, LABEL, COLORS, strict=True):
            d = data.query("model==@name and curve==@chart")
            assert len(d) == 1001 and d["count"].eq(10).all()
            score = models[models.name == name][metric].mean()
            for ax in axes:
                ax.plot(
                    d.x,
                    d["mean"],
                    label=f"{label}   {score:.5f}",
                    color=color,
                    lw=1.8,
                    ls="--" if name == "Central" else "-",
                )
                ax.fill_between(
                    d.x,
                    (d["mean"] - d["std"]).clip(0, 1),
                    (d["mean"] + d["std"]).clip(0, 1),
                    color=color,
                    alpha=0.09,
                )
                ax.set(xlabel=x, ylabel=y, ylim=(0, 1.02))
                ax.grid(alpha=0.18)
        axes[0].set(xlim=(0, 1), title="Full range")
        axes[1].set(
            xlim=(0.75, 1) if chart == "PR" else (0, 0.01),
            title="High recall" if chart == "PR" else "Low false alarm rate",
        )
        axes[0].legend(loc="lower left" if chart == "PR" else "lower right", fontsize=8)
        export(
            fig,
            CHART / chart.lower(),
            f"Test {chart} curves across ten partitions",
            "Bands show ±1 SD. Legend gives mean per-seed trapezoidal AUC from original scores. The grid is for display only.",
        )


if __name__ == "__main__":
    curves(tables())
    crypto()
