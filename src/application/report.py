"""Public CSV to manuscript figures, Markdown and IEEE-style LaTeX."""

import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUT = Path(os.environ.get("FLMAIDS_OUTPUT", "results/15_application"))
MODES = ["classical", "lattice", "fresh", "psk", "adaptive", "persistent", "recovery"]
LABELS = [
    "Classical PSK",
    "Lattice full",
    "Hybrid full",
    "Hybrid PSK",
    "Hybrid PSK + AEE",
    "Persistent",
    "Recovery",
]
COLORS = ["#165994", "#bd5518"]


def save(fig, name):
    for ax in fig.axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
    fig.savefig(OUT / f"{name}.png", dpi=300)
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def figures(d, t, s):
    curves = pd.read_csv(OUT / "curves.csv")
    fig, axes = plt.subplots(2, 2, figsize=(10, 7), layout="constrained")
    for i, (name, g) in enumerate(d.groupby("method")):
        color = COLORS[i]
        for ax, key, metric, xlabel, ylabel in [
            (axes[0, 0], "PR", "pr_auc", "Recall", "Precision"),
            (axes[0, 1], "ROC", "roc_auc", "False positive rate", "Recall"),
        ]:
            sub = curves[(curves.method == name) & (curves.curve == key)]
            for j, (_, v) in enumerate(sub.groupby("seed")):
                ax.plot(
                    v.x,
                    v.y,
                    color=color,
                    alpha=0.55,
                    lw=1.1,
                    label=f"{name}  {g[metric].mean():.3f}" if j == 0 else None,
                )
            ax.set(
                xlabel=xlabel,
                ylabel=ylabel,
                xlim=(0, 1 if key == "PR" else 0.25),
                ylim=(0, 1.04),
            )
            ax.legend(fontsize=8)
        fields = ["balanced_accuracy", "precision", "recall", "f1"]
        axes[1, 0].bar(
            np.arange(4) + 0.36 * (i - 0.5),
            g[fields].mean() * 100,
            yerr=g[fields].std() * 100,
            capsize=3,
            width=0.36,
            color=color,
            label=name,
        )
        h = t[t.method == name]
        axes[1, 1].bar(
            np.arange(4) + 0.36 * (i - 0.5),
            h[[f"malicious_t{k}" for k in range(1, 5)]].mean() * 100 / 154,
            width=0.36,
            color=color,
        )
    axes[1, 0].set_xticks(range(4), ["Balanced acc.", "Precision", "Recall", "F1"])
    axes[1, 0].set(ylabel="Test score (%)", ylim=(0, 100))
    axes[1, 1].set_xticks(range(4), ["Allow", "Monitor", "Step-up", "Deny"])
    axes[1, 1].set_ylabel("Malicious days (%)")
    for ax, title in zip(
        axes.flat,
        [
            "A   Precision–recall",
            "B   ROC, low false-positive region",
            "C   Raw alerts · mean ± SD",
            "D   EWMA tier before account holds",
        ],
        strict=True,
    ):
        ax.set_title(title, loc="left")
    save(fig, "detection")
    m = s.groupby("mode").mean(numeric_only=True).loc[MODES]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    for ax, key, title, scale in zip(
        axes.flat[:3],
        ["overhead_bytes", "total_s", "access_us"],
        [
            "A   Framing and TLS overhead (MB)",
            "B   Application runtime (s)",
            "C   Policy processing (µs per day)",
        ],
        [1e6, 1, 1],
        strict=True,
    ):
        ax.barh(
            LABELS,
            m[key] / scale,
            xerr=s.groupby("mode")[key].std().loc[MODES] / scale,
            capsize=2,
            color=["#67829b"] * 2 + ["#165994"] * 3 + ["#117960"] * 2,
        )
        ax.invert_yaxis()
        ax.set_title(title, loc="left")
    ax = axes[1, 1]
    ax.hist(
        s.full_ms,
        bins=np.arange(0, 6, 0.25) if s.full_ms.max() < 5.75 else 12,
        color=COLORS[0],
        label="Full",
    )
    ax.hist(
        s.resumed_ms.dropna(),
        bins=np.arange(0, 6, 0.25) if s.resumed_ms.max() < 5.75 else 12,
        color=COLORS[1],
        alpha=0.8,
        label="Resumed",
    )
    ax.set(
        title="D   Handshake means across runs",
        xlabel="Mean handshake per run (ms)",
        ylabel="Runs",
    )
    ax.legend()
    save(fig, "transport")


def main():
    controls, matched, d, t, s, aes = [
        pd.read_csv(OUT / f"{k}.csv")
        for k in ["controls", "matched", "detection", "temporal", "security", "aes"]
    ]
    tex = []
    lines = [
        "# FLMAIDS application results",
        "",
        "[Run the demonstration](../../docs/application/README.md) · [Paper audit](../../docs/application/AUDIT.md) · [LaTeX tables](tables.tex) · [Means and sample SDs](summary.csv)",
        "",
        "Five synthetic departments, 22,094 test days and 154 positives. Results below are separate from the [CERT benchmark](../../docs/blend/README.md). All detection means use five model seeds. The synthetic test window appeared in earlier research. These are retrospective results.",
        "",
    ]
    summary = []

    def table(title, columns, rows):
        lines.extend(
            [
                "### " + title,
                "",
                "| " + " | ".join(columns) + " |",
                "|---" + "|---:" * (len(columns) - 1) + "|",
            ]
        )
        tex.extend(
            [
                r"\begin{table*}[t]",
                r"\centering\footnotesize",
                r"\caption{" + title + "}",
                r"\begin{tabular}{l" + "r" * (len(columns) - 1) + "}",
                r"\hline",
                " & ".join(columns) + r" \\ \hline",
            ]
        )
        for row in rows:
            lines.append("| " + " | ".join(row) + " |")
            tex.append(" & ".join(row) + r" \\")
        tex.extend([r"\hline", r"\end{tabular}", r"\end{table*}", ""])
        lines.append("")

    for study, g in [
        ("Screening controls", controls),
        ("Equal budget, 120 trees each", matched),
        ("Validation-selected ensembles", d),
        ("EWMA risk at 0.70 before persistent holds", t),
    ]:
        for method, v in g.groupby("method"):
            for key in v.select_dtypes("number").columns.difference(["seed", "idx"]):
                summary.append(
                    [study, method, key, len(v), v[key].mean(), v[key].std()]
                )
        m = g.groupby("method").mean(numeric_only=True)
        table(
            study,
            [
                "Model",
                "Acc.",
                "BA",
                "Prec.",
                "Recall",
                "F1",
                "FPR",
                "PR-AUC",
                "ROC-AUC",
            ],
            [
                [name]
                + [
                    f"{r[k]:.4f}"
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
                for name, r in m.iterrows()
            ],
        )
    lines += [
        "[Screening](controls.csv) · [Validation](validation.csv) · [Frozen configuration](lock.json) · [Matched](matched.csv) · [Ensembles](detection.csv) · [EWMA](temporal.csv) · [Curve points](curves.csv)",
        "",
        "All rates are fractions. PR-AUC uses trapezoidal integration. Average precision is separately recorded. The ensemble comparison permits different tree counts. At 120 trees each, Bagging achieved higher mean F1 and balanced accuracy while Cyclic sent fewer bytes. Neither achieved the target of 97% balanced accuracy and 90% F1. Predicting benign throughout yields 99.30% accuracy and zero F1.",
        "",
    ]
    rows = []
    for name, g in [("Control", controls), ("Matched", matched), ("Ensemble", d)]:
        for method, r in g.groupby("method").mean(numeric_only=True).iterrows():
            payload = (
                r.payload if name == "Control" else r.download_bytes + r.upload_bytes
            )
            rows.append(
                [
                    name,
                    method,
                    f"{r.train_s:.3f}",
                    f"{r.infer_ms:.2f}",
                    f"{r.model_bytes / 1000:.2f}",
                    f"{payload / 1e6:.3f}",
                ]
            )
    table(
        "Offline model costs",
        ["Study", "Method", "Fit s", "Infer ms", "Model kB", "Traffic MB"],
        rows,
    )
    lines += [
        "Inference covers the entire test batch. Federated tree inference includes five local model loads per component. Controls use loaded models. Traffic excludes final deployment here. Each curve shows one seed. Legends give mean full-domain AUC. Bars in panel D show the daily risk tier before account holds.",
        "",
        "![Detection](detection.png)",
        "",
        "[Vector detection figure](detection.pdf)",
        "",
    ]
    m = s.groupby("mode").mean(numeric_only=True).loc[MODES]
    for mode, g in s.groupby("mode"):
        for k in g.select_dtypes("number").columns.difference(["seed"]):
            if g[k].notna().all():
                summary.append(["Security", mode, k, len(g), g[k].mean(), g[k].std()])
    table(
        "Authenticated loopback delivery, three seeds",
        [
            "Mode",
            "Full n",
            "PSK n",
            "Full ms",
            "PSK ms",
            "FL s",
            "Total s",
            "Wire MB",
            "Extra MB",
        ],
        [
            [
                label,
                str(int(r.full)),
                str(int(r.resumed)),
                f"{r.full_ms:.3f}",
                f"{r.resumed_ms:.3f}" if r.resumed else "--",
                f"{r.fl_s:.3f}",
                f"{r.total_s:.3f}",
                f"{r.wire_bytes / 1e6:.3f}",
                f"{r.overhead_bytes / 1e6:.3f}",
            ]
            for label, (_, r) in zip(LABELS, m.iterrows(), strict=True)
        ],
    )
    table(
        "TLS CPU and employee policy",
        [
            "Mode",
            "Write ms",
            "Read ms",
            "Policy us/day",
            "Allow",
            "Monitor",
            "Hold",
            "Deny",
        ],
        [
            [
                label,
                f"{r.write_cpu_ms:.2f}",
                f"{r.read_cpu_ms:.2f}",
                f"{r.access_us:.2f}",
            ]
            + [f"{r[f'decision{i}']:.1f}" for i in range(1, 5)]
            for label, (_, r) in zip(LABELS, m.iterrows(), strict=True)
        ],
    )
    lines += [
        f"All {len(s)} secured runs verified the same update transcript per seed and reproduced model and prediction digests. Hybrid PSK reduced overhead from {m.loc['fresh', 'overhead_bytes'] / 1e6:.3f} to {m.loc['psk', 'overhead_bytes'] / 1e6:.3f} MB on the same reconnect schedule. Persistent links had the smallest overhead. Recovery exercises ticket reuse after planned disconnects. AEE changes resource key handling only. All modes produced the same access outcomes per seed.",
        "",
        f"Across {len(aes)} isolated AES-256-GCM operations on component models, mean encryption was {aes.encrypt_us.mean():.2f} µs and decryption {aes.decrypt_us.mean():.2f} µs. These timings exclude TLS. TLS read/write CPU includes protocol processing. Policy latency includes denials and holds. No remote employee network or human MFA delay was measured.",
        "",
        "[Transport measurements](security.csv) · [AES trials](aes.csv) · [Vector security figure](transport.pdf)",
        "",
        "![Security](transport.png)",
        "",
        "Bars show means and sample SDs across three runs. The histogram counts run means, excluding absent resumptions. Different connection lifetimes change the handshake count. Small wall-time differences on this shared host are descriptive.",
        "",
    ]
    pd.DataFrame(
        summary, columns=["study", "method", "metric", "n", "mean", "sample_sd"]
    ).to_csv(OUT / "summary.csv", index=False)
    (OUT / "tables.tex").write_text("\n".join(tex))
    (OUT / "README.md").write_text("\n".join(lines))
    figures(d, t, s)


if __name__ == "__main__":
    main()
