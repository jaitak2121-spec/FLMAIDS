"""Generate aggregate comparison and paper assets. Runs do not contain user identities."""

import shutil
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.target23.run import OUT

P = OUT / "paper"
P.mkdir(exist_ok=True)
for f in Path("results/22_edition/paper").iterdir():
    if f.suffix in {".tex", ".png", ".pdf"} and f.name not in {"main.pdf", "main.tex"}:
        shutil.copyfile(f, P / f.name)
data = []
for name, trees in [("cert", 900), ("synthetic", 480), ("long", 900)]:
    a = pd.read_csv(OUT / (name + "_runs.csv"))
    lock = pd.read_csv(OUT / (name + "_locked.csv"))
    a = a.merge(
        lock[["seed", "arm", "variant", "cut"]],
        on=["seed", "arm"],
        validate="many_to_one",
    )
    a["trees"] = np.where((a.arm == "original") & (a.dataset != "CERT"), 240, trees)
    a["series"] = name
    if name != "cert":
        a["onset"] = a.first_tp / a.first_n
    data.append(a)
df = pd.concat(data, ignore_index=True)
assert len(df) == 180
for metric, ratio in [
    ("precision", df.tp / (df.tp + df.fp)),
    ("recall", df.tp / (df.tp + df.fn)),
    ("f1", 2 * df.tp / (2 * df.tp + df.fp + df.fn)),
    ("fpr", df.fp / (df.tn + df.fp)),
    ("accuracy", (df.tp + df.tn) / (df.tp + df.tn + df.fp + df.fn)),
    ("balanced", 0.5 * (1 + df.recall - df.fpr)),
]:
    np.testing.assert_allclose(df[metric], ratio)
df.to_csv(OUT / "runs.csv", index=False)
cols = [
    "accuracy",
    "balanced",
    "precision",
    "recall",
    "f1",
    "fpr",
    "ap",
    "roc",
    "tp",
    "fn",
    "fp",
    "tn",
    "first_tp",
    "first_n",
    "onset",
]
groups = ["dataset", "series", "trees", "arm", "variant"]
s = df.groupby(groups, sort=False)[cols].agg(["mean", "std"])
s.columns = ["_".join(k) for k in s.columns]
s = s.reset_index()
s.to_csv(OUT / "summary.csv", index=False)
t = s[s.dataset != "Transfer"].copy()
t["order"] = t.arm.map({"original": 0, "limited": 1, "F1": 2, "balanced": 3})
t = t.sort_values(["dataset", "trees", "order"])
names = {"original": "Original", "balanced": "BA", "limited": "Capped", "F1": "F1"}


def pair(row, k):
    return f"{100 * row[k + '_mean']:.2f}" + r"$\pm$" + f"{100 * row[k + '_std']:.2f}"


lines = [
    r"\begin{tabular}{@{}llrrrrrrrrr@{}}\toprule",
    r"Cohort & Rule & Trees & BA & Precision & Recall & F1 & FPR & Caught & Missed & False alarms\\\midrule",
]
for _, r in t.iterrows():
    values = [
        r.dataset,
        names[r.arm],
        str(r.trees),
        pair(r, "balanced"),
        *[f"{100 * r[k + '_mean']:.2f}" for k in ("precision", "recall")],
        pair(r, "f1"),
        f"{r.fpr_mean * 100:.3f}",
        *[f"{r[k + '_mean']:.1f}" for k in ("tp", "fn", "fp")],
    ]
    lines.append(" & ".join(values) + r"\\")
    if r.arm == "balanced":
        lines.append(r"\midrule")
lines[-1] = r"\bottomrule\end{tabular}"
(P / "operating.tex").write_text("\n".join(lines))
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 9,
        "pdf.fonttype": 42,
        "axes.axisbelow": True,
        "legend.fancybox": False,
        "legend.edgecolor": "black",
    }
)
f, axes = plt.subplots(1, 3, figsize=(10, 3.15), layout="constrained")
for ax, (_, block) in zip(axes, t.groupby("series", sort=False)):
    for j, (col, label, color, hatch) in enumerate(
        [
            ("balanced", "Balanced accuracy", "#244F73", "xx"),
            ("precision", "Precision", "#327638", "XX"),
            ("f1", "F1", "#AC2926", ".."),
        ]
    ):
        b = ax.bar(
            np.arange(len(block)) + (j - 1) * 0.25,
            block[col + "_mean"] * 100,
            0.245,
            label=label,
            edgecolor=color,
            facecolor="white",
            hatch=hatch,
            lw=1.1,
        )
        ax.bar_label(b, fmt="%.1f", rotation=90, padding=2, fontsize=7)
    ax.set_xticks(range(len(block)), [names[v] for v in block.arm], fontsize=8)
    ax.set_title(
        {
            "cert": "CERT · 900 trees",
            "synthetic": "Synthetic · 240 / 480 trees",
            "long": "Synthetic · 900 trees",
        }[block.series.iloc[0]]
    )
    ax.set_ylim(0, 122)
    ax.set_yticks(range(0, 101, 20))
    ax.grid(axis="y", ls="--", alpha=0.5)
    ax.tick_params(direction="in", top=True, right=True)
axes[0].set_ylabel("Score (%)")
axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=3)
f.savefig(P / "operating_points.pdf", bbox_inches="tight")
f.savefig(OUT / "operating_points.png", dpi=300, bbox_inches="tight")
plt.close(f)
cost = []
for name in ["components", "long_costs"]:
    g = pd.read_csv(OUT / (name + ".csv"))
    for n in [240, 480] if name == "components" else [900]:
        q = (
            (g[g["index"] < n // 120] if n != 900 else g)
            .groupby("seed")[
                ["train_s", "upload_bytes", "download_bytes", "model_bytes"]
            ]
            .sum()
        )
        q["trees"] = n
        q["MB"] = (q.upload_bytes + q.download_bytes) / 1e6
        cost.append(q.reset_index())
pd.concat(cost).to_csv(OUT / "fit_costs.csv", index=False)
print(
    s[
        [
            "dataset",
            "trees",
            "arm",
            "variant",
            "balanced_mean",
            "precision_mean",
            "recall_mean",
            "f1_mean",
            "fp_mean",
            "first_tp_mean",
        ]
    ]
    .round(4)
    .to_string(index=False)
)

if Path("results/22_edition/paper/main.tex").exists():
    source = Path("results/22_edition/paper/main.tex").read_text()
    anchor = r"\clearpage" + "\n" + r"\subsection{Security Layer}"
    assert source.count(anchor) == 1
    fragment = Path(__file__).with_name("section.tex").read_text()
    source = source.replace(anchor, fragment + anchor)
    source = source.replace(
        "On independent synthetic records, a sequence-aware cyclic model raised recall from 59.35\\% to 66.23\\% but triggered 22.6 additional false alarms per run.",
        r"Optimizing balanced accuracy alone yielded 99.78\% on CERT and 93.78\% on independent simulations, but precision fell to 44.31\% and 11.87\%, respectively.",
    )
    source = source.replace(
        "Retaining the original operating point preserves the emphasis on recall.",
        r"The F1-oriented alternative achieved 94.12\% F1 at 94.67\% recall. The original cutoff remains preferable when missed detections are costly.",
    )
    source = source.replace(
        "Independent simulations expose a limitation hidden by aggregate accuracy.",
        r"The 95.55\% balanced accuracy target was not met on both datasets. Independent simulations expose a limitation hidden by aggregate accuracy.",
    )
    (P / "main.tex").write_text(source)


dep = pd.read_csv(OUT / "departments.csv").query(
    "population == 0 and arm in ['original','balanced']"
)
grouped = dep.groupby(["department", "arm"])[
    ["tp", "fn", "fp", "balanced", "precision", "f1"]
].mean()
grouped.to_csv(OUT / "local_comparison.csv")
u = (
    df.query("dataset=='Transfer' and arm=='balanced'")
    .groupby(["trees", "population"])[cols]
    .mean()
)
u.to_csv(OUT / "replications.csv")
lines = [
    r"\begin{tabular}{@{}llrrrrrr@{}}\toprule",
    r"Trees & Population & BA & Precision & Recall & F1 & FPR & False alarms\\\midrule",
]
for (trees, pop), row in u.iterrows():
    lines.append(
        " & ".join(
            [
                str(trees),
                str(pop),
                *[
                    f"{row[k] * 100:.2f}"
                    for k in ("balanced", "precision", "recall", "f1", "fpr")
                ],
                f"{row.fp:.1f}",
            ]
        )
        + r"\\"
    )
lines.append(r"\bottomrule\end{tabular}")
(P / "replications.tex").write_text("\n".join(lines))
fig, axes = plt.subplots(1, 2, figsize=(9, 3), layout="constrained")
for ax, col, title in zip(
    axes, ["tp", "fp"], ["Malicious days caught", "False alarms"]
):
    for i, (arm, label, color, pattern) in enumerate(
        [
            ("original", "Original (240 trees)", "#244F73", "xx"),
            ("balanced", "BA rule (480 trees)", "#327638", "XX"),
        ]
    ):
        g = grouped.xs(arm, level="arm")
        b = ax.bar(
            np.arange(len(g)) + (i - 0.5) * 0.37,
            g[col],
            0.365,
            facecolor="white",
            edgecolor=color,
            hatch=pattern,
            lw=1.2,
            label=label,
        )
        ax.bar_label(b, fmt="%.1f", padding=2, fontsize=7)
    ax.set_xticks(range(len(g)), g.index, fontsize=8)
    ax.set_title(title)
    ax.set_ylim(0, 1.23 * grouped[col].max())
    ax.grid(axis="y", ls="--", alpha=0.45)
    ax.tick_params(direction="in", top=True, right=True)
    ax.legend(fontsize=8, loc="upper left")
fig.savefig(P / "workload.pdf", bbox_inches="tight")
fig.savefig(OUT / "workload.png", dpi=300, bbox_inches="tight")
plt.close(fig)
