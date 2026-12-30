"""Rebuild the paper's tables and plots from experiment outputs."""

import matplotlib

matplotlib.use("Agg")
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t

from src.edition.study import BAG, CYC, OUT

P = OUT / "paper"
P.mkdir(exist_ok=True)


def read(name):
    return pd.read_csv(OUT / (name + ".csv"))


past = Path("results/20_investigation")
c = pd.read_csv(past / "cert.csv").rename(columns={"roc_auc": "roc"})
r = read("runs")
r["first"] = r.first_tp / r.first_n
cost = read("costs")
cost["payload_bytes"] = cost.upload_bytes + cost.download_bytes
keys = ["method", "seed", "arm"]
q = read("locked")[keys + ["mix"]].merge(cost, on=["method", "seed"])
q = q[(q.kind.eq("profile") & (q.mix < 1)) | (q.kind.eq("sequence") & (q.mix > 0))]
z = (
    q.groupby(keys)[["model_bytes", "payload_bytes", "train_s", "steps"]]
    .sum()
    .reset_index()
)
r = r.merge(z, on=keys, validate="many_to_one")
r["study"] = np.where(r.population.eq(0), "Synthetic", "Transfer")
c["study"] = "CERT"
c["arm"] = "frozen"
cs = read("cert_replay")
assert len(c) == 20 and len(r) == 80 and len(cs) == 20
for df in [r, c, cs]:
    np.testing.assert_allclose(
        df.accuracy, (df.tp + df.tn) / (df.tp + df.tn + df.fp + df.fn)
    )
    np.testing.assert_allclose(df.balanced, (1 + df.recall - df.fpr) / 2)
    np.testing.assert_allclose(df.f1, 2 * df.tp / (2 * df.tp + df.fp + df.fn))
alt = cs.query("arm=='sensitivity'").assign(method=BAG, study="CERT")
allruns = pd.concat([c, alt, r], ignore_index=True)
allruns["MB"] = allruns.payload_bytes / 1e6
allruns["kB"] = allruns.model_bytes / 1e3
allruns.to_csv(OUT / "combined.csv", index=False)
M = [
    "accuracy",
    "balanced",
    "precision",
    "recall",
    "f1",
    "fpr",
    "ap",
    "roc",
    "first",
    "tn",
    "fp",
    "fn",
    "tp",
    "train_s",
    "infer_ms",
    "MB",
    "kB",
]


def stats(df, g, cols, name):
    a = df.groupby(g, sort=False)[cols].agg(["mean", "std", "count"])
    a.columns = ["_".join(i) for i in a.columns]
    a.to_csv(OUT / (name + ".csv"))


stats(allruns, ["study", "method", "arm"], M, "summary")
stats(
    read("departments"),
    ["department", "method", "arm"],
    M[:8] + M[9:13],
    "site_summary",
)
paired = []
for (study, method), g in allruns.groupby(["study", "method"]):
    if g.arm.nunique() != 2:
        continue
    if study == "Transfer":
        g = g.groupby(["population", "arm"])[M[:9]].mean().reset_index()
    for key in M[:9]:
        a = g.pivot(
            index="population" if study == "Transfer" else "seed",
            columns="arm",
            values=key,
        )
        d = (
            a.sensitivity - a.frozen if study == "CERT" else a.candidate - a.baseline
        ).dropna()
        if len(d):
            w = t.ppf(0.975, len(d) - 1) * d.sem()
            paired.append(
                [
                    study,
                    method,
                    key,
                    len(d),
                    d.mean(),
                    d.std(),
                    d.mean() - w,
                    d.mean() + w,
                    (d > 0).sum(),
                ]
            )
pd.DataFrame(
    paired,
    columns=[
        "study",
        "method",
        "metric",
        "pairs",
        "delta",
        "sd",
        "low95",
        "high95",
        "wins",
    ],
).to_csv(OUT / "paired.csv", index=False)
screen = pd.read_csv("docs/daily/runs.csv")
screen["balanced"] = (1 + screen.recall - screen.fpr) / 2
screen = screen.rename(columns={"roc_auc": "roc"})
stats(
    screen,
    ["method", "mode"],
    M[:8] + ["seconds", "bytes", "model_bytes", "recall1", "recall2", "recall3"],
    "screen",
)
l1 = pd.read_csv("results/13_two_layer/l1.csv")
l2 = pd.read_csv("results/13_two_layer/l2.csv")
tr = pd.read_csv("docs/blend/transport.csv")
assert tr.identical.all() and l2.groupby("seed").digest.nunique().eq(1).all()
for df, g, name in [
    (l1, ["rule", "keys"], "access"),
    (l2, ["mode"], "transport"),
    (tr, ["arm"], "secured_fit"),
]:
    stats(df, g, list(df.select_dtypes("number").columns.drop("seed")), name)


def tab(name, heads, rows):
    lines = [
        "\\begin{tabular}{@{}l" + "r" * (len(heads) - 1) + "@{}}\\toprule",
        " & ".join(heads) + r"\\\midrule",
    ]
    for row in rows:
        lines.append(" & ".join(row) + r"\\")
    (P / (name + ".tex")).write_text("\n".join(lines + [r"\bottomrule\end{tabular}"]))


def val(x, n=2):
    return f"{x.mean():.{n}f}"


def pm(x):
    return "$" + f"{100 * x.mean():.2f}\\pm{100 * x.std():.2f}$"


def short(m):
    return m.replace("FedXgb", "")


rows = []
for (m, mode), g in screen.groupby(["method", "mode"], sort=False):
    rows.append(
        [
            m,
            mode,
            val(g.accuracy * 100, 3),
            pm(g.balanced),
            val(g.precision * 100),
            val(g.recall * 100),
            pm(g.f1),
            val(g.ap, 3),
            val(g.fpr * 100, 3),
            val(g.seconds),
            val(g.bytes / 1e6),
        ]
    )
tab(
    "screen",
    [
        "Method",
        "Split",
        "Acc.",
        "Balanced",
        "Prec.",
        "Recall",
        "F1",
        "AP",
        "FPR",
        "s",
        "MB",
    ],
    rows,
)
rows = []
costrows = []
for (st, m, arm), g in allruns.groupby(["study", "method", "arm"], sort=False):
    rows.append(
        [
            st,
            short(m),
            arm,
            val(g.accuracy * 100, 3),
            pm(g.balanced),
            val(g.precision * 100),
            val(g.recall * 100),
            pm(g.f1),
            val(g.fpr * 100, 3),
            val(g.ap, 3),
            val(g.roc, 4),
        ]
    )
    if st != "Transfer" and arm != "sensitivity":
        costrows.append(
            [
                st,
                short(m),
                arm,
                val(g.train_s),
                val(g.infer_ms),
                val(g.MB),
                val(g.kB, 1),
                val(g.fp, 1),
                val(g.fn, 1),
            ]
        )
tab(
    "comparison",
    [
        "Data",
        "Method",
        "Rule",
        "Acc.",
        "Balanced",
        "Prec.",
        "Recall",
        "F1",
        "FPR",
        "AP",
        "ROC",
    ],
    rows,
)
tab(
    "cost",
    ["Data", "Method", "Rule", "Fit (s)", "Batch (ms)", "MB", "Model kB", "FP", "FN"],
    costrows,
)
tab(
    "lone",
    [
        "Policy",
        "Keys",
        "False denials",
        "Misuse denied",
        "Grants in error",
        "Extra challenges",
        r"Mean $\mu$s",
        r"p95 $\mu$s",
    ],
    [
        [a, b]
        + [
            val(g[x])
            for x in [
                "false_denials",
                "malicious_denied",
                "unauthorized_grants",
                "unnecessary_challenges",
                "mean_us",
                "p95_us",
            ]
        ]
        for (a, b), g in l1.groupby(["rule", "keys"])
    ],
)
tab(
    "ltwo",
    [
        "Mode",
        "Full",
        "Resumed",
        "Open reuse",
        "Wire MB",
        "Extra MB",
        "Mean ms",
        "p95 ms",
    ],
    [
        [
            a,
            val(g.full, 0),
            val(g.resumed, 0),
            val(g.open_events, 0),
            val(g.wire_bytes / 1e6),
            val(g.overhead_bytes / 1e6),
            val(g.mean_ms, 3),
            val(g.p95_ms, 3),
        ]
        for a, g in l2.groupby("mode")
    ],
)

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 9,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)
colors = ["#244F73", "#327638", "#AC2926", "#96720C", "#6E288A", "#006A60"]
patterns = ["xx", "XX", "..", "//", "\\\\", "++"]
plt.rcParams.update(
    {
        "axes.spines.top": True,
        "axes.spines.right": True,
        "xtick.top": True,
        "ytick.right": True,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "grid.linestyle": "--",
        "legend.fancybox": False,
        "legend.edgecolor": "black",
        "hatch.linewidth": 0.85,
    }
)


def labelled(ax, bars, digits, vertical=False):
    ax.bar_label(
        bars, fmt=f"%.{digits}f", padding=3, rotation=90 if vertical else 0, fontsize=7
    )
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.55)


def save(f, name):
    f.savefig(P / (name + ".pdf"), bbox_inches="tight")
    f.savefig(OUT / (name + ".png"), dpi=300, bbox_inches="tight")
    plt.close(f)


def bars(ax, df, col, labels, by):
    for i, (m, g) in enumerate(df.groupby(by, sort=False)):
        a = (
            g.groupby("arm" if by == "method" else "department")[col]
            .agg(["mean", "std"])
            .reindex(labels)
        )
        bars_i = ax.bar(
            np.arange(len(labels)) + (i - 0.5) * 0.37,
            a["mean"] * 100,
            0.34,
            yerr=a["std"] * 100,
            capsize=2,
            label=short(m),
            edgecolor=colors[i],
            facecolor="white",
            hatch=patterns[i],
        )
        labelled(ax, bars_i, 1)
        for t0 in ax.texts[-len(labels) :]:
            t0.set_fontsize(6.5)
    ax.set_xticks(range(len(labels)), labels)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)


f, axes = plt.subplots(1, 3, figsize=(9, 2.6), layout="constrained")
for ax, col, title in zip(
    axes,
    ["balanced", "f1", "first"],
    ["Balanced accuracy", "F1 score", "First-day recall"],
):
    bars(ax, r[r.population == 0], col, ["baseline", "candidate"], "method")
    ax.set_title(title + " (%)")
    ax.set_ylim(0, 100)
axes[2].legend(ncol=2, fontsize=7, loc="upper center")
save(f, "detection")
f, axes = plt.subplots(1, 2, figsize=(9, 2.7), layout="constrained")
sites = read("departments")
for ax, m in zip(axes, [BAG, CYC]):
    bars(ax, sites[sites.method == m], "recall", list(sites.department.unique()), "arm")
    ax.set_title(short(m) + " recall (%)")
    ax.set_ylim(0, 124)
    ax.tick_params(axis="x", labelsize=8)
    ax.legend(ncol=2, fontsize=7, loc="upper center")
save(f, "sites")
f, axes = plt.subplots(2, 2, figsize=(8, 5.2), layout="constrained")
for j, df in enumerate(
    [pd.read_csv(past / "cert_curves.csv").assign(arm="frozen"), read("curves")]
):
    for i, typ in enumerate(["PR", "ROC"]):
        ax = axes[j, i]
        for n, ((method, arm), g) in enumerate(
            df[df.curve == typ].groupby(["method", "arm"])
        ):
            for k, (_, d) in enumerate(g.groupby("seed")):
                ax.plot(
                    d.x,
                    d.y,
                    color=colors[n],
                    alpha=0.6,
                    lw=0.9,
                    ls="--" if arm == "baseline" else "-",
                    label=short(method) + " " + arm if k == 0 else None,
                )
        ax.set(
            xlim=(0, 1 if i == 0 else 0.05),
            ylim=(0, 1.03),
            xlabel="Recall" if not i else "False positive rate",
            ylabel="Precision" if not i else "Recall",
            title=["CERT", "Synthetic"][j] + " / " + typ,
        )
        ax.grid(alpha=0.2)
        ax.legend(fontsize=7, loc="lower left" if not i else "lower right")
save(f, "curves")
f, axes = plt.subplots(1, 2, figsize=(8, 2.4), layout="constrained")
for ax, col, title, s in zip(
    axes,
    ["mean_ms", "overhead_bytes"],
    ["Exchange latency (ms)", "Additional traffic (MB)"],
    [1, 1e-6],
):
    a = l2.groupby("mode")[col].agg(["mean", "std"]) * s
    for j, (mode, row) in enumerate(a.iterrows()):
        labelled(
            ax,
            ax.bar(
                mode,
                row["mean"],
                yerr=row["std"],
                capsize=2,
                facecolor="white",
                edgecolor=colors[j],
                hatch=patterns[j],
                lw=1.25,
            ),
            3 if s == 1 else 2,
        )
    ax.set_ylim(0, (a["mean"] + a["std"]).max() * 1.23)
    ax.set_title(title)
    ax.tick_params(axis="x", labelsize=7)
save(f, "transport")
f, axes = plt.subplots(2, 2, figsize=(7, 4), layout="constrained")
for ax, ((m, a), g) in zip(axes.flat, r[r.population == 0].groupby(["method", "arm"])):
    v = g[["tn", "fp", "fn", "tp"]].mean().to_numpy().reshape(2, 2)
    ax.imshow(
        v / v.sum(axis=1, keepdims=True), vmin=0, vmax=1, cmap="Blues", aspect="auto"
    )
    for (i, j), value in np.ndenumerate(v):
        ax.text(
            j,
            i,
            f"{value:,.1f}",
            ha="center",
            va="center",
            color="white" if i == j else "#17324c",
        )
    ax.set_xticks([0, 1], ["Clear", "Alert"])
    ax.set_yticks([0, 1], ["Benign", "Malicious"])
    ax.set_title(short(m) + " / " + a)
save(f, "confusion")

local = pd.read_csv(OUT / "departments.csv").query("population==0")
records = []
for name, group in local.groupby("department"):
    values = []
    for method in (BAG, CYC):
        for arm in ("baseline", "candidate"):
            block = group[(group.method == method) & (group.arm == arm)]
            values.extend(
                [f"{100 * block.recall.mean():.1f}", f"{block.fp.mean():.1f}"]
            )
    records.append([name, str(int(group.iloc[0].tp + group.iloc[0].fn)), *values])
tab(
    "local",
    [
        "Site",
        "Positive",
        "B recall",
        "FP",
        "B+ recall",
        "FP",
        "C recall",
        "FP",
        "C+ recall",
        "FP",
    ],
    records,
)

for name, frame, methods, metrics, ticks in [
    (
        "overview",
        screen[screen["mode"] != "iid"],
        ["XGBoost", "MLP", "FedAvg", "FedProx", BAG, CYC],
        ["ap", "roc", "f1", "precision"],
        ["PR-AUC (AP)", "ROC-AUC", "F1 score", "Precision"],
    ),
    (
        "optimized",
        c,
        [CYC, BAG],
        ["balanced", "ap", "precision", "recall", "f1"],
        ["Balanced accuracy", "PR-AUC (AP)", "Precision", "Recall", "F1 score"],
    ),
]:
    f, ax = plt.subplots(
        figsize=(8.6, 3.35 if name == "overview" else 2.6), layout="constrained"
    )
    w = 0.77 / len(methods)
    for i, m in enumerate(methods):
        v = frame[frame.method == m][metrics].mean()
        center = np.arange(len(metrics)) + (i - (len(methods) - 1) / 2) * w
        label = m + " (central)" if i < 2 and name == "overview" else m
        b = ax.bar(
            center,
            v * (1 if name == "overview" else 100),
            w,
            facecolor="white",
            edgecolor=colors[i],
            hatch=patterns[i],
            lw=1.25,
            label=label,
        )
        labelled(ax, b, 2 if name == "overview" else 1, name == "overview")
    ax.set_xticks(range(len(ticks)), ticks)
    ax.set_ylim(0, 1.25 if name == "overview" else 121)
    ax.set_ylabel("Score" if name == "overview" else "Score (%)")
    ax.legend(
        ncol=3 if name == "overview" else 2,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.13),
    )
    save(f, name)

f, axes = plt.subplots(1, 4, figsize=(9, 2.35), layout="constrained")
for ax, key, unit in zip(
    axes,
    ["train_s", "infer_ms", "model_bytes", "payload_bytes"],
    ["Training (s)", "Inference (ms)", "Model (kB)", "Payload (MB)"],
):
    data = c.groupby("method")[key].mean().reindex([BAG, CYC]) / {
        "model_bytes": 1000,
        "payload_bytes": 1e6,
    }.get(key, 1)
    for i, height in enumerate(data):
        labelled(
            ax,
            ax.bar(
                i,
                height,
                0.68,
                facecolor="white",
                edgecolor=colors[i],
                hatch=patterns[i],
                lw=1.2,
            ),
            2 if key == "train_s" else 1,
        )
    ax.set_xticks([0, 1], ["Bagging", "Cyclic"], fontsize=8)
    ax.set_ylim(0, 1.27 * data.max())
    ax.set_ylabel(unit)
save(f, "resources")

scenarios = ["recall1", "recall2", "recall3"]
c.groupby("method")[scenarios].agg(["mean", "std"]).to_csv(OUT / "scenarios.csv")
f, (ax, bx) = plt.subplots(1, 2, figsize=(9, 2.65), layout="constrained")
for i, m in enumerate([BAG, CYC]):
    block = c[c.method == m].sort_values("seed")
    b = ax.bar(
        np.arange(3) + (i - 0.5) * 0.34,
        block[scenarios].mean() * 100,
        0.34,
        edgecolor=colors[i],
        hatch=patterns[i],
        facecolor="white",
        lw=1.2,
        label=short(m),
    )
    labelled(ax, b, 2)
    bx.plot(
        block.seed.astype(str),
        block.f1 * 100,
        marker=["o", "^"][i],
        color=colors[i],
        label=short(m),
    )
ax.set_xticks(range(3), ["S1 (16 days)", "S2 (226 days)", "S3 (2 days)"])
ax.set_ylabel("Recall (%)")
ax.set_ylim(0, 132)
ax.legend(ncol=2, loc="upper center", fontsize=8)
bx.set_xlabel("Training seed")
bx.set_ylabel("F1 score (%)")
bx.grid(axis="y", alpha=0.5)
bx.legend(ncol=2, loc="lower left", fontsize=8)
bx.set_ylim(73, 100)
save(f, "scenario")
