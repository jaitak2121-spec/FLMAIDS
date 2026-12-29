"""Paper companions for the fixed synthetic history ablation."""

import numpy as np
import pandas as pd

from src.application.audit import BASE
from src.application.core import BAG, CYC, OUT
from src.application.report import LABELS, MODES, plt, save


def report():
    if OUT.resolve() == BASE.resolve():
        raise ValueError("Use the audit directory")
    plt.rcParams.update(
        {"axes.titleweight": "bold", "font.size": 9, "pdf.fonttype": 42}
    )
    d, t, s, c, v, e, h = [
        pd.read_csv(OUT / (n + ".csv"))
        for n in [
            "detection",
            "temporal",
            "security",
            "curves",
            "convergence",
            "errors",
            "holds",
        ]
    ]
    old = pd.read_csv(BASE / "detection.csv")
    for folder, version in [(OUT, "history"), (BASE, "original")]:
        sec = pd.read_csv(folder / "security.csv")
        assert len(sec) == 21 and sec.verified.all()
        check = sec.merge(
            h[h.version == version], on="seed", validate="m:1", suffixes=("", "_audit")
        )
        assert (
            len(check) == 21
            and check.decisions_digest.eq(check.decisions_digest_audit).all()
        )
    bars = ["#97c5e3", "#ed706b", "#ce262e", "#1f77b4", "#289540", "#71639b", "#369896"]
    fig, a = plt.subplots(2, 2, figsize=(10, 6.6), layout="constrained")
    for i, (method, name) in enumerate([(BAG, "Bagging"), (CYC, "Cyclic")]):
        color = bars[3] if not i else "#e37516"
        for ax, key, metric in [(a[0, 0], "PR", "pr_auc"), (a[0, 1], "ROC", "roc_auc")]:
            for j, (_, g) in enumerate(
                c[(c.method == method) & (c.curve == key)].groupby("seed")
            ):
                ax.plot(
                    g.x,
                    g.y,
                    color=color,
                    lw=1,
                    alpha=0.65,
                    label=f"{name}   {d[d.method == method][metric].mean():.3f}"
                    if not j
                    else None,
                )
            ax.legend()
            ax.set_ylim(0, 1.04)
        g = v[v.method == method].groupby("step").validation_pr_auc.mean()
        a[1, 0].plot(
            g.index,
            g,
            "o-",
            ms=3,
            label=name + (" • rounds" if not i else " • steps"),
            color=color,
        )
    a[0, 0].set(
        title="Test precision–recall", xlabel="Recall", ylabel="Precision", xlim=(0, 1)
    )
    a[0, 1].set(
        title="Test ROC", xlabel="False positive rate", ylabel="Recall", xlim=(0, 0.25)
    )
    a[1, 0].set(
        title="Federated convergence",
        xlabel="Round or sequential step (log scale)",
        ylabel="Validation PR-AUC",
        xscale="log",
    )
    a[1, 0].legend()
    for k, label in enumerate(["Copy", "Send", "Admin"], 1):
        g = e[(e.version == "history") & (e.group == "scenario") & (e.value == str(k))]
        a[1, 1].bar(
            np.arange(2) + (k - 2) * 0.24,
            (g.tp / g.positive).groupby(g.method).mean().loc[[BAG, CYC]],
            width=0.24,
            label=label,
        )
    a[1, 1].set(title="Synthetic scenario recall", ylabel="Test recall", ylim=(0, 1.04))
    a[1, 1].set_xticks([0, 1], ["Bagging", "Cyclic"])
    a[1, 1].legend(ncol=3, fontsize=8)
    save(fig, "detection")
    m = s.groupby("mode").mean(numeric_only=True).loc[MODES]
    std = s.groupby("mode").std(numeric_only=True).loc[MODES]

    def panels(file, fields):
        fig, axes = plt.subplots(
            1, len(fields), figsize=(4 * len(fields), 3.45), layout="constrained"
        )
        for ax, (field, scale, title, unit) in zip(axes, fields, strict=True):
            z = m[field] / scale
            b = ax.bar(range(7), z, yerr=std[field] / scale, capsize=2, color=bars)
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
            ax.set(
                title=title, ylabel=unit, ylim=(0, 1.28 * max(z + std[field] / scale))
            )
            ax.bar_label(b, fmt="%.2f", fontsize=8, padding=2)
        save(fig, file)

    panels(
        "transport",
        [
            ("full_ms", 1, "Full handshake", "ms per handshake"),
            ("overhead_bytes", 1e6, "Traffic above payload", "MB per run"),
            ("fl_s", 1, "Federated training and delivery", "Seconds per run"),
        ],
    )
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.45), layout="constrained")
    for j, method in enumerate([BAG, CYC]):
        for i, (kind, count) in enumerate([("benign", 21940), ("malicious", 154)]):
            k = j * 2 + i
            z = (
                t[t.method == method][[f"{kind}_t{x}" for x in range(1, 5)]].mean()
                * 100
                / count
            )
            axes[0].bar(
                np.arange(4) + (k - 1.5) * 0.2,
                z,
                width=0.2,
                label=method[6:] + " · " + kind,
                color=["#4574a1", "#dd5255", "#73b6af", "#ef861a"][k],
            )
    axes[0].set(
        title="Daily policy before persistent holds",
        ylabel="Share within class (%)",
        ylim=(0, 107),
    )
    axes[0].set_xticks(range(4), ["Allow", "Monitor", "Step-up", "Deny"])
    axes[0].legend(fontsize=8)
    names = ["psk", "adaptive"]
    axes[1].bar(
        [0, 1],
        m.loc[names, "access_us"],
        yerr=std.loc[names, "access_us"],
        color=bars[3:5],
        capsize=3,
        width=0.55,
    )
    axes[1].set_xticks([0, 1], ["Fixed key", "Adaptive keys"])
    axes[1].set(title="Bagging employee policy", ylabel="µs per local decision")
    save(fig, "policy")
    summary = []
    tex = []

    def table(title, columns, rows):
        tex.extend(
            [
                r"\begin{table*}[!htbp]",
                r"\centering\footnotesize",
                r"\caption{" + title + "}",
                r"\begin{tabular}{l" + "r" * (len(columns) - 1) + "}",
                r"\hline",
                " & ".join(columns) + r" \\ \hline",
            ]
        )
        tex.extend(" & ".join(row) + r" \\" for row in rows)
        tex.extend([r"\hline", r"\end{tabular}", r"\end{table*}"])

    def stats(study, group, frame):
        for field, g in frame.select_dtypes("number").items():
            if field != "seed" and g.notna().all():
                summary.append([study, group, field, len(g), g.mean(), g.std()])

    rows = []
    for tag, frame in [("Original", old), ("History", d), ("History EWMA", t)]:
        for method, g in frame.groupby("method"):
            stats(tag, method, g)
            rows.append(
                [tag + " " + method[6:]]
                + [
                    f"{g[k].mean():.4f}"
                    for k in [
                        "accuracy",
                        "balanced_accuracy",
                        "precision",
                        "recall",
                        "f1",
                        "fpr",
                        "pr_auc",
                        "roc_auc",
                    ]
                ]
            )
    table(
        "Synthetic detection, five seeds. EWMA precedes account holds.",
        ["Model", "Acc.", "BA", "Prec.", "Recall", "F1", "FPR", "PR-AUC", "ROC-AUC"],
        rows,
    )
    replica = pd.read_csv(OUT / "replication.csv")
    rows = []
    for (variant, method), g in replica.groupby(["version", "method"]):
        stats("Replication " + variant, method, g)
        rows.append(
            [variant.title() + " " + method[6:]]
            + [
                f"{g[k].mean():.4f}"
                for k in [
                    "accuracy",
                    "balanced_accuracy",
                    "precision",
                    "recall",
                    "f1",
                    "fpr",
                    "pr_auc",
                    "roc_auc",
                ]
            ]
        )
    table(
        "New simulated population, unchanged models and thresholds, five seeds.",
        ["Model", "Acc.", "BA", "Prec.", "Recall", "F1", "FPR", "PR-AUC", "ROC-AUC"],
        rows,
    )
    for name, g in s.groupby("mode"):
        stats("Security", name, g)
    for name, g in h.groupby("version"):
        stats("Holds", name, g)
    table(
        "Hybrid and control channels, three seeds. Local policy includes blocked actions.",
        [
            "Channel",
            "Full",
            "PSK",
            "Full ms",
            "PSK ms",
            "FL s",
            "Wire MB",
            "Extra MB",
            r"Policy $\mu$s",
        ],
        [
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
        ],
    )
    table(
        "Bagging account holds, five seeds. Counts are mean active days except accounts.",
        [
            "Variant",
            "Accounts",
            "Direct benign",
            "Carried benign",
            "Benign denied",
            "Malicious denied",
        ],
        [
            [name]
            + [
                f"{g[k].mean():.1f}"
                for k in [
                    "accounts",
                    "benign_direct",
                    "benign_carried",
                    "benign_denied",
                    "malicious_denied",
                ]
            ]
            for name, g in h.groupby("version")
        ],
    )
    block = tex.index(r"\end{table*}", tex.index(r"\end{table*}") + 1) + 1
    for name, part in [("detection", tex[:block]), ("security", tex[block:])]:
        (OUT / f"{name}-tables.tex").write_text("\n".join(part) + "\n")
    (OUT / "tables.tex").write_text("\n".join(tex) + "\n")
    pd.DataFrame(
        summary, columns=["study", "method", "metric", "n", "mean", "sample_sd"]
    ).to_csv(OUT / "summary.csv", index=False)


if __name__ == "__main__":
    report()
