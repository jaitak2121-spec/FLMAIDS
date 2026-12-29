"""Rebuild paired statistics, standalone tables and plots from the recorded trials."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

from src.application.report import COLORS, LABELS, MODES, OUT, plt, save

METHODS = ["FedXgbBagging", "FedXgbCyclic"]
MEASURES = [
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "f1",
    "fpr",
    "pr_auc",
    "roc_auc",
    "train_s",
    "payload_mb",
    "model_kb",
]


def pair(dataset, metric, values):
    diff = values.iloc[:, 0] - values.iloc[:, 1]
    margin = t.ppf(0.975, len(diff) - 1) * diff.sem()
    return [
        dataset,
        metric,
        len(diff),
        diff.mean(),
        diff.std(),
        diff.mean() - margin,
        diff.mean() + margin,
        int((diff > 0).sum()),
    ]


def datasets():
    syn = pd.read_csv(OUT / "detection.csv")
    syn["payload_mb"] = (syn.upload_bytes + syn.download_bytes) / 1e6
    cert = pd.read_csv(OUT / "cert.csv").rename(
        columns={"balanced": "balanced_accuracy"}
    )
    cert["payload_mb"] = cert.payload_bytes / 1e6
    for d in [cert, syn]:
        d["model_kb"] = d.model_bytes / 1000
    return {"CERT": cert, "Clients": syn}


def summarize(data, sec, *, release=False):
    stats = []
    paired = []

    def record(source, model, g):
        for key, v in g.items():
            if v.notna().all():
                stats.append([source, model, key, len(v), v.mean(), v.std()])

    for study, d in data.items():
        measures = MEASURES.copy()
        if release:
            measures = [
                k
                for k in measures + ["infer_ms", "peak_rss_mb", "delta_rss_mb"]
                if k in d
            ]
        for name, g in d.groupby("method"):
            record(study, name, g[measures])
        if study == "Controls":
            continue
        for k in measures:
            a = d.pivot(index="seed", columns="method", values=k)[METHODS]
            assert a.notna().all().all()
            paired.append(pair(study, k, a))
    old = pd.read_csv(
        Path(
            "results/17_review/detection.csv"
            if release
            else "results/16_audit/detection.csv"
        )
    )
    for method in METHODS:
        for k in ["balanced_accuracy", "precision", "recall", "f1", "pr_auc"]:
            a = pd.concat(
                [
                    d[d.method == method].set_index("seed")[k]
                    for d in [data["Clients"], old]
                ],
                axis=1,
            )
            assert a.notna().all().all()
            paired.append(
                pair(
                    (
                        "Matched minus previous "
                        if release
                        else "Variation minus history "
                    )
                    + method,
                    k,
                    a,
                )
            )
    assert (
        sec.verified.all()
        and sec.groupby("seed")[
            [
                "decisions_digest",
                "payload_bytes" if release else "baseline_decisions_digest",
                "transcript",
            ]
        ]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    assert len(sec) == 21 and sec.groupby("seed")["mode"].nunique().eq(7).all()
    for name, g in sec.groupby("mode"):
        record("TLS", name, g.select_dtypes("number").drop(columns="seed"))
    if release:
        for name, g in pd.read_csv(OUT / "recovery.csv").groupby("workflow"):
            record("Access", name, g.select_dtypes("number").drop(columns="seed"))
    for a, b in [("psk", "fresh"), ("adaptive", "psk")]:
        for k in ["fl_s", "total_s", "overhead_bytes", "access_us"]:
            paired.append(
                pair(
                    a + " minus " + b,
                    k,
                    sec.pivot(index="seed", columns="mode", values=k)[[a, b]],
                )
            )
    pd.DataFrame(
        stats, columns=["study", "method", "metric", "n", "mean", "sample_sd"]
    ).to_csv(OUT / "summary.csv", index=False)
    paired = pd.DataFrame(
        paired,
        columns=[
            "study",
            "metric",
            "n",
            "difference",
            "sample_sd",
            "lower95",
            "upper95",
            "positive_pairs",
        ],
    )
    paired.to_csv(OUT / "paired.csv", index=False)
    return paired


def table(title, head, rows):
    return "\n".join(
        [
            r"\begin{table*}[!htbp]",
            r"\centering\footnotesize\setlength{\tabcolsep}{4pt}",
            r"\caption{" + title + "}",
            r"\begin{tabular}{l" + "r" * (len(head) - 1) + "}",
            r"\hline",
            " & ".join(head) + r" \\ \hline",
            *[" & ".join(r) + r" \\" for r in rows],
            r"\hline",
            r"\end{tabular}",
            r"\end{table*}",
            "",
        ]
    )


def tables(data, s, h, extra=None):
    score = []
    cost = []

    def pm(v):
        return f"{v.mean():.2f} $\\pm$ {v.std():.2f}"

    for source, d in data.items():
        for name, g in d.groupby("method"):
            key = source + " " + name[6:]
            score.append(
                [key, str(len(g))]
                + [
                    pm(100 * g[k])
                    for k in ["balanced_accuracy", "precision", "recall", "f1"]
                ]
                + [f"{g.fpr.mean() * 100:.3f}"]
            )
            cost.append(
                [
                    key,
                    f"{g.steps.iloc[0]:.0f}",
                    pm(g.train_s),
                    pm(g.payload_mb),
                    pm(g.model_kb),
                    f"{g.pr_auc.mean():.4f}",
                    f"{g.roc_auc.mean():.6f}",
                ]
            )
    x = table(
        "Test percentages, mean and sample SD. FPR is a mean. CERT uses temporal F2 decisions and clients use raw validation F1 cutoffs.",
        ["Study", "Seeds", "BA", "Precision", "Recall", "F1", "FPR"],
        score,
    )
    x += table(
        "Offline cost and ranking. Steps count parallel rounds or sequential visits. Areas use the full domain.",
        ["Study", "Steps", "Fit s", "Payload MB", "Model kB", "PR-AUC", "ROC-AUC"],
        cost,
    )
    if extra:
        principal = x
        scores = []
        resources = []
        for source, d in {**data, **extra}.items():
            for name, g in d.groupby("method"):
                label = source + " " + name.removeprefix("FedXgb")
                if source in extra:
                    scores.append(
                        [label]
                        + [
                            f"{100 * g[k].mean():.2f}"
                            for k in (
                                "accuracy",
                                "balanced_accuracy",
                                "precision",
                                "recall",
                                "f1",
                            )
                        ]
                        + [
                            f"{g.fpr.mean() * 100:.3f}",
                            f"{g.pr_auc.mean():.4f}",
                            f"{g.roc_auc.mean():.4f}",
                        ]
                    )
                if "train_s" in g:
                    resources.append(
                        [
                            label,
                            f"{100 * g.accuracy.mean():.3f}",
                            pm(g.infer_ms),
                            pm(g.peak_rss_mb),
                            f"{g.train_s.mean():.2f}",
                            f"{g.payload_mb.mean():.2f}",
                            f"{g.model_kb.mean():.1f}",
                        ]
                    )
        x += table(
            "Independent clients, five seeds. Controls use the original population. Fresh uses new employees and frozen detectors. Rates in percent.",
            [
                "Study",
                "Acc.",
                "BA",
                "Prec.",
                "Recall",
                "F1",
                "FPR",
                "PR-AUC",
                "ROC-AUC",
            ],
            scores,
        )
        x += table(
            "Batch scoring and shared-process memory. Fit and communication exclude deployment and TLS.",
            [
                "Study",
                r"Acc. (\%)",
                "Infer ms",
                "Peak RSS MB",
                "Fit s",
                "MB",
                "kB model",
            ],
            resources,
        )
        (OUT / "principal.tex").write_text(principal)
        (OUT / "comparators.tex").write_text(x[len(principal) :])
    m = s.groupby("mode").mean(numeric_only=True).loc[MODES]
    rows = [
        [
            name,
            str(int(r.full)),
            str(int(r.resumed)),
            f"{r.full_ms:.3f}",
            f"{r.resumed_ms:.3f}" if r.resumed else "--",
            f"{r.fl_s:.3f}",
            f"{r.wire_bytes / 1e6:.3f}",
            f"{r.overhead_bytes / 1e6:.3f}",
            f"{r.access_us:.2f}",
        ]
        for name, (_, r) in zip(LABELS, m.iterrows(), strict=True)
    ]
    y = table(
        "Client simulation, Bagging, three seeds. Hybrid modes use ML-DSA-65 authentication. No early data.",
        [
            "Mode",
            "Full",
            "PSK",
            "Full ms",
            "PSK ms",
            "FL s",
            "Wire MB",
            "Extra MB",
            r"Local $\mu$s",
        ],
        rows,
    )
    rows = []
    for pre, name in (
        [("baseline_", "No proof"), ("single_", "One low"), ("", "Sustained")]
        if extra
        else [("baseline_", "No proof"), ("", "Simulated review")]
    ):
        rows.append(
            [name]
            + [
                f"{h[pre + k].mean():.1f}"
                for k in [
                    "restored",
                    "pending",
                    "benign_direct",
                    "benign_carried",
                    "malicious_carried",
                    "malicious_released",
                ]
            ]
        )
    y += table(
        "Employee review scenarios. Mean counts over three seeds. Carried days occur below the daily deny tier.",
        [
            "Workflow",
            "Restored",
            "Pending",
            "Benign direct",
            "Benign carried",
            "Malicious carried",
            "Malicious released",
        ],
        rows,
    )
    for name, value in [("models", x), ("security", y), ("tables", x + y)]:
        (OUT / (name + ".tex")).write_text(value)


def figures(data, sec, h, *, release=False):
    plt.rcParams.update(
        {"font.size": 9, "axes.titleweight": "bold", "pdf.fonttype": 42}
    )
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.2), layout="constrained")
    for ax, (name, d) in zip(axes[0], data.items(), strict=True):
        for j, (method, g) in enumerate(d.groupby("method")):
            scores = g[["balanced_accuracy", "precision", "recall", "f1"]] * 100
            ax.bar(
                np.arange(4) + 0.36 * (j - 0.5),
                scores.mean(),
                width=0.36,
                color=COLORS[j],
                yerr=scores.std(),
                capsize=3,
                label=method[6:],
            )
        ax.set_xticks(range(4), ["Balanced acc.", "Precision", "Recall", "F1"])
        ax.set(
            title="CERT r4.2  /  900 trees each"
            if name == "CERT"
            else (
                "Independent clients  /  240 trees each"
                if release
                else "Independent clients  /  240 vs 480 trees"
            ),
            ylim=(0, 130),
            yticks=range(0, 101, 20),
            ylabel="Test score (%)",
        )
        ax.legend(ncol=2, loc="upper right", frameon=False)
    for ax, key, title, unit in zip(
        axes[1],
        ["train_s", "payload_mb"],
        ["Offline training", "Serialized updates and broadcasts"],
        ["Seconds", "MB"],
        strict=True,
    ):
        for i, d in enumerate(data.values()):
            for j, (_, g) in enumerate(d.groupby("method")):
                v = g[key]
                bar = ax.bar(
                    i + 0.34 * (j - 0.5),
                    v.mean(),
                    width=0.34,
                    yerr=v.std(),
                    capsize=3,
                    color=COLORS[j],
                )
                ax.bar_label(bar, fmt="%.2f", padding=3)
        ax.set_xticks([0, 1], ["CERT", "Independent clients"])
        ax.set(title=title, ylabel=unit, ylim=(0, ax.get_ylim()[1] * 1.15))
    save(fig, "comparison")
    if release:
        fig, panels = plt.subplots(2, 2, figsize=(10.8, 7.1), layout="constrained")
        axes = panels[0]
        left, right = panels[1]
        prefix = pd.read_csv(OUT / "prefix.csv")
        scenarios = pd.read_csv(OUT / "scenarios.csv")
        for j, method in enumerate(METHODS):
            g = prefix[prefix.method == method].groupby("steps").validation_pr_auc
            v = g.mean()
            left.plot(
                v.index,
                v,
                "o-",
                ms=3,
                color=COLORS[j],
                label=method[6:] + (" rounds" if j == 0 else " steps"),
            )
            left.fill_between(
                v.index, v - g.std(), v + g.std(), color=COLORS[j], alpha=0.12
            )
        left.set(
            xlabel="Parallel round / sequential step",
            ylabel="Validation PR-AUC",
            title="Matched ensemble prefixes",
        )
        left.legend(fontsize=8)
        scenarios["recall"] = scenarios.caught / scenarios.positives
        for i, (k, subset) in enumerate(scenarios.groupby("scenario")):
            g = subset.groupby("method").recall
            right.bar(
                np.arange(2) + 0.24 * (i - 1),
                g.mean()[METHODS],
                yerr=g.std()[METHODS],
                capsize=2,
                width=0.24,
                color=[*COLORS, "#28764b"][i],
                label=f"S{k} (n={subset.positives.iloc[0]})",
            )
        right.set_xticks([0, 1], ["Bagging", "Cyclic"])
        right.set(
            ylabel="Test recall",
            title="Independent incident scenarios",
            ylim=(0, 1.16),
            yticks=np.arange(0, 1.1, 0.2),
        )
        right.legend(loc="upper right", ncol=3, frameon=False, fontsize=8)
    else:
        fig, axes = plt.subplots(1, 2, figsize=(9, 3.45), layout="constrained")
    curves = pd.read_csv(OUT / "curves.csv")
    for ax, curve, key, xlabel, ylabel in [
        (axes[0], "PR", "pr_auc", "Recall", "Precision"),
        (axes[1], "ROC", "roc_auc", "False positive rate", "Recall"),
    ]:
        for j, method in enumerate(METHODS):
            d = data["Clients"]
            mean = d[d.method == method][key].mean()
            g = curves[(curves.method == method) & (curves.curve == curve)]
            for i, (_, line) in enumerate(g.groupby("seed")):
                ax.plot(
                    line.x,
                    line.y,
                    lw=1,
                    alpha=0.7,
                    color=COLORS[j],
                    label=f"{method[6:]}  {mean:.3f}" if i == 0 else None,
                )
        ax.set(
            xlabel=xlabel,
            ylabel=ylabel,
            title="Independent clients  /  " + curve,
            xlim=(0, 1 if curve == "PR" else 0.25),
            ylim=(0, 1.04),
        )
        ax.legend(fontsize=8)
    save(fig, "curves")
    fig, axes = plt.subplots(1, 3, figsize=(11.7, 3.35), layout="constrained")
    for ax, k, den, name, unit in zip(
        axes,
        ["overhead_bytes", "fl_s", "access_us"],
        [1e6, 1, 1],
        ["Above payload", "Training and delivery", "Local employee policy"],
        ["MB per run", "Seconds per run", "µs per request"],
        strict=True,
    ):
        g = sec.groupby("mode")[k]
        b = ax.bar(
            range(7),
            g.mean()[MODES] / den,
            yerr=g.std()[MODES] / den,
            capsize=2,
            color=[
                "#81b7da",
                "#ec8064",
                "#ba3d37",
                "#196598",
                "#278460",
                "#845e97",
                "#378e99",
            ],
        )
        ax.bar_label(b, fmt="%.2f", padding=3, fontsize=8)
        ax.set_xticks(
            range(7),
            [
                "Classic",
                "Lattice",
                "Fresh",
                "PSK",
                "Adaptive",
                "Persistent",
                "Recovery",
            ],
            rotation=35,
            ha="right",
        )
        ax.set(title=name, ylabel=unit, ylim=(0, ax.get_ylim()[1] * 1.13))
    save(fig, "security")
    fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.1), layout="constrained")
    for ax, metric, title in zip(
        axes,
        ["benign_carried", "malicious_released"],
        ["Benign days under earlier holds", "Malicious days granted access"],
        strict=True,
    ):
        prefixes = ["baseline_", "single_", ""] if release else ["baseline_", ""]
        for row in h.itertuples():
            ax.plot(
                range(len(prefixes)),
                [getattr(row, pre + metric) for pre in prefixes],
                "o-",
                label=str(row.seed),
            )
        ax.set_xticks(
            range(len(prefixes)),
            ["No proof", "One low", "Sustained"]
            if release
            else ["No proof", "Simulated review"],
        )
        ax.set(title=title, ylabel="Active days")
        ax.set_ylim(bottom=0)
    axes[0].legend(title="Seed", fontsize=8)
    save(fig, "recovery")


def run():
    data = datasets()
    s = pd.read_csv(OUT / "reviewed_security.csv")
    summarize(data, s)
    h = s[s["mode"] == "recovery"]
    tables(data, s, h)
    figures(data, s, h)


if __name__ == "__main__":
    run()
