"""Create the printable study pages and CSV tables from public study records."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle

from scripts.result_tables import ARMS, BASE, CHART, ROOT, STUDY

DEST = STUDY / "print"
INK = "#142F48"
TEAL = "#007766"
NAVY = "#2265A6"
ORANGE = "#C15A22"
SLATE = "#4F6375"
PAL = [ORANGE, NAVY, TEAL]
LABELS = ["Cyclic 120", "Bagging 120", "Bagging 90"]
ORDER = ["Cyclic", "Bagging", "Selected"]
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "pdf.fonttype": 42,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#9AABB7",
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": SLATE,
        "ytick.color": SLATE,
        "axes.titleweight": "bold",
        "axes.titlepad": 9,
    }
)


def page(i, section, title, subtitle, caption):
    fig = plt.figure(figsize=(11.69, 8.27))
    fig.text(
        0.053,
        0.946,
        f"FLMAIDS     /     {section.upper()}",
        color=TEAL,
        weight="bold",
        size=10,
    )
    fig.text(
        0.948,
        0.946,
        f"CERT r4.2      •      {i:02d} / 05",
        ha="right",
        color=SLATE,
        size=10,
    )
    fig.text(0.052, 0.883, title, weight="bold", size=21)
    fig.text(0.054, 0.842, subtitle, color=SLATE, size=11)
    fig.add_artist(
        Rectangle(
            (0.054, 0.076), 0.894, 0.002, transform=fig.transFigure, color="#AEC3D0"
        )
    )
    fig.text(0.054, 0.038, caption, size=9, color=SLATE)
    return fig


def table(fig, num, title, df, top, height, first=0.225):
    df.to_csv(DEST / f"table{num}.csv", index=False)
    fig.text(0.054, top, f"Table {num}   {title}", size=11, weight="bold", color=INK)
    ax = fig.add_axes([0.054, top - height - 0.013, 0.894, height])
    ax.axis("off")

    def fmt(v):
        if pd.isna(v):
            return "—"
        if isinstance(v, str):
            return v
        return f"{v:,.3f}"

    rows = [[fmt(z) for z in r] for r in df.itertuples(index=False, name=None)]
    t = ax.table(
        cellText=rows,
        colLabels=df.columns,
        cellLoc="right",
        colLoc="right",
        bbox=[0, 0, 1, 1],
        colWidths=[first] + [(1 - first) / (df.shape[1] - 1)] * (df.shape[1] - 1),
    )
    t.auto_set_font_size(False)
    t.set_fontsize(9.5)
    for (i, j), cell in t.get_celld().items():
        cell.set_linewidth(0)
        cell.PAD = 0.055
        if j == 0:
            cell.get_text().set_ha("left")
        if i == 0:
            cell.set_facecolor(INK)
            cell.set_text_props(weight="bold", color="white", fontsize=9)
        else:
            cell.set_facecolor("#F0F5F8" if i % 2 else "white")
            if rows[i - 1][0] in [
                "Bagging 90",
                "A2   Persistent",
                "E5   Fixed session keys",
            ]:
                cell.set_facecolor("#DAF0E9")
                cell.set_text_props(weight="bold", color="#035C51")


def panel(fig, box, title):
    ax = fig.add_axes(box)
    ax.set_title(title, loc="left", size=11.3)
    ax.grid(axis="y", color="#E1E7EB", lw=0.65)
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=9)
    return ax


def group(ax, data, names, units="", places=1, cap=None):
    for i, vals in enumerate(data):
        w = 0.76 / len(data)
        x = np.arange(len(names)) + (i - (len(data) - 1) / 2) * w
        bars = ax.bar(x, vals, width=w * 0.91, color=PAL[i])
        ax.bar_label(bars, fmt=f"%.{places}f", padding=2, fontsize=8.5)
    ax.set_xticks(range(len(names)), names)
    ax.set_ylim(0, cap or np.max(data) * 1.24)
    if units:
        ax.set_ylabel(units)


def legend(fig, labels, palette, y):
    from matplotlib.patches import Patch

    fig.legend(
        handles=[Patch(color=c, label=n) for c, n in zip(palette, labels, strict=True)],
        loc="center",
        bbox_to_anchor=(0.5, y),
        frameon=False,
        ncol=len(labels),
        fontsize=10,
    )


def detection(m):
    fig = page(
        1,
        "Detection",
        "How often did we detect a malicious day?",
        "A common 2011 window contains 244 malicious and 83,785 benign account-days. Each result averages 10 assignments.",
        "Hit / 18 counts distinct malicious accounts flagged on a positive day. PR and ROC are areas. BA gives both classes equal weight.",
    )
    cols = [
        "accuracy",
        "balanced",
        "precision",
        "recall",
        "f1",
        "pr_auc",
        "roc_auc",
        "fpr",
    ]
    d = m[cols] * 100
    d.index = ["Pooled XGBoost 120", *LABELS]
    d.columns = ["Acc. %", "BA %", "P %", "R %", "F1 %", "PR %", "ROC %", "FPR %"]
    rows = pd.read_csv(CHART / "accounts.csv")
    accounts = rows.groupby("model").detected_accounts.mean()
    assert rows.malicious_accounts.eq(18).all()
    d["Hit / 18"] = accounts.loc[m.index].to_numpy()
    table(
        fig,
        1,
        "Detection and unique malicious accounts identified at the validation F1 cutoff",
        d.rename_axis("Model and trees").reset_index(),
        0.775,
        0.207,
    )
    legend(fig, LABELS, PAL, 0.494)
    ax = panel(fig, [0.09, 0.188, 0.384, 0.237], "A   Detection and ranking")
    group(
        ax,
        m.loc[ORDER, ["balanced", "pr_auc", "roc_auc"]].values * 100,
        ["Balanced acc.", "PR-AUC", "ROC-AUC"],
        "%",
        cap=113,
    )
    ax = panel(fig, [0.567, 0.188, 0.366, 0.237], "B   Precision, recall and F1")
    group(
        ax,
        m.loc[ORDER, ["precision", "recall", "f1"]].values * 100,
        ["Precision", "Recall", "F1"],
        "%",
        cap=113,
    )
    fig.text(
        0.054,
        0.104,
        "Bagging 120 led the federated models on balanced accuracy. Bagging 90 averaged 26.2 misses and 40.6 false denials.",
        size=10,
    )
    return fig


def scenarios(m):
    fig = page(
        2,
        "Detection by scenario",
        "Where did recall fall?",
        "The two most common scenarios cover 242 of 244 positive days. The remaining two days make scenario 3 uncertain.",
        "Sources: curves.csv, learning.csv and models.csv. Mean lines use ten assignments. Tree counts measure fitted trees across clients.",
    )
    c = pd.read_csv(CHART / "curves.csv")
    h = pd.read_csv(BASE / "learning.csv")
    idx = json.loads((BASE / "lock.json").read_text())["idx"]
    for i, (k, lab) in enumerate(
        [("PR", "Precision vs. recall"), ("ROC", "ROC at low false alarm rates")]
    ):
        ax = panel(
            fig,
            [0.09 + i * 0.47, 0.538, 0.38, 0.178],
            ("A   " if i == 0 else "B   ") + lab,
        )
        for model, color in zip(ORDER, PAL, strict=True):
            z = c.query("model==@model and curve==@k")
            ax.plot(
                z.x,
                z["mean"],
                color=color,
                lw=2,
                ls="--" if model == "Selected" else "-",
            )
        ax.set(
            xlabel="Recall" if i == 0 else "False positive rate",
            ylabel="Precision" if i == 0 else "Recall",
            xlim=(0, 1 if i == 0 else 0.01),
            ylim=(0, 1.04),
        )
    legend(fig, LABELS, PAL, 0.788)
    a = panel(fig, [0.09, 0.231, 0.38, 0.162], "C   Validation average precision")
    for (method, i), color in zip(
        [("FedXgbCyclic", 0), ("FedXgbBagging", 0), ("FedXgbBagging", idx)],
        PAL,
        strict=True,
    ):
        z = h[(h.method == method) & (h.idx == i)].groupby("trees").val_ap.mean()
        a.plot(z.index, z.values, color=color, marker=".", lw=1.8)
    a.set(xlabel="Trees fitted", ylabel="AP", ylim=(0, 1.06))
    cols = ["recall1", "recall2", "recall3"]
    ax = panel(fig, [0.56, 0.231, 0.38, 0.162], "D   Scenario recall (%)")
    group(
        ax,
        m.loc[ORDER, cols].values * 100,
        ["S1 · 16 days", "S2 · 226 days", "S3 · 2 days"],
        cap=117,
    )
    d = m[cols].copy() * 100
    d["PR-AUC %"] = m.pr_auc * 100
    d["F1 %"] = m.f1 * 100
    d.columns = ["Scenario 1 %", "Scenario 2 %", "Scenario 3 %", "PR-AUC %", "F1 %"]
    d.index = ["Pooled XGBoost 120", *LABELS]
    d.rename_axis("Model and trees").to_csv(DEST / "scenario_recall.csv")
    fig.text(
        0.054,
        0.108,
        "The 90-tree detector caught 74.38% of scenario 1, 90.66% of scenario 2 and 50% of scenario 3 days.",
        size=10,
    )
    return fig


def costs(m):
    fig = page(
        3,
        "Resource costs",
        "What did parallel fitting save?",
        "The 120-tree controls use the same tree count. Five simultaneous updates complete one Bagging round.",
        "Source: models.csv. Fit excludes TLS. Prediction covers 84,029 days. Memory is full process RSS. MB and kB use decimal units.",
    )
    d = m[
        [
            "rounds",
            "seconds",
            "infer_ms",
            "rss_mb",
            "model_bytes",
            "payload",
            "balanced",
        ]
    ].copy()
    d["payload"] /= 1e6
    d["model_bytes"] /= 1e3
    d["balanced"] *= 100
    d.columns = [
        "Rounds",
        "Fit s",
        "Infer ms",
        "RAM MB",
        "Size kB",
        "Payload MB",
        "BA %",
    ]
    d.index = ["Pooled XGBoost 120", *LABELS]
    table(
        fig,
        2,
        "Training, prediction and communication",
        d.rename_axis("Model and trees").reset_index(),
        0.775,
        0.205,
    )
    for i, (col, key, scale) in enumerate(
        [
            ("A   Fit time (s)", "seconds", 1),
            ("B   Model (kB)", "model_bytes", 0.001),
            ("C   Exchange (MB)", "payload", 1e-6),
        ]
    ):
        ax = panel(fig, [0.092 + 0.30 * i, 0.185, 0.25, 0.257], col)
        bars = ax.bar(range(3), m.loc[ORDER, key] * scale, color=PAL, width=0.64)
        ax.bar_label(bars, fmt="%.2f", padding=2)
        ax.set_xticks(range(3), ["Cyclic\n120", "Bagging\n120", "Bagging\n90"])
        ax.set_ylim(0, ax.get_ylim()[1] * 1.12)
    fig.text(
        0.054,
        0.106,
        "The 90-tree fit saved 52.2% of training time versus Bagging 120. Peak memory rose by 5.1 MB and balanced accuracy fell 0.20 points.",
        size=9.5,
    )
    return fig


def gate():
    fig = page(
        4,
        "Employee access",
        "Did adaptive keys change who was denied?",
        "The employee gate evaluated one simulated 4 KiB request per active day. Both encryption policies made identical decisions.",
        "Sources: access.csv and tiers.csv. Percentages use the true class as denominator. Benign challenges count simulated prompts.",
    )
    a = (
        pd.read_csv(BASE / "access.csv")
        .groupby("policy")
        .mean(numeric_only=True)
        .loc[["static", "E5", "E6"]]
    )
    data = a[["tp", "fp", "fn", "benign_challenges", "mean_us", "p95_us"]].copy()
    data.columns = [
        "Denied",
        "False denial",
        "Misses",
        "Benign MFA",
        "Mean µs",
        "P95 µs",
    ]
    data.index = ["Allow all", "E5   Fixed session keys", "E6   Tier-derived keys"]
    table(
        fig,
        3,
        "Mean counts per evaluation window and local latency",
        data.rename_axis("Policy").reset_index(),
        0.775,
        0.16,
        0.251,
    )
    tier = pd.read_csv(ROOT / "07_ewma_and_access_control/tiers.csv")
    for i, label in enumerate(["Benign", "Malicious"]):
        ax = panel(
            fig, [0.09 + 0.463 * i, 0.194, 0.381, 0.306], f"{'AB'[i]}   {label} days"
        )
        z = tier[tier.label == label]
        a = z[["tier1", "tier2", "tier3", "tier4"]].div(z.days, axis=0) * 100
        bars = ax.bar(
            range(4),
            a.mean(),
            color=["#22749A", "#168274", "#C77A19", "#BE483A"],
            width=0.69,
        )
        ax.bar_label(bars, fmt="%.2f%%", padding=3, fontsize=9)
        ax.set_xticks(range(4), ["Allow", "Monitor", "Step-up", "Deny"])
        ax.set(ylim=(0, 115), ylabel="Share of days (%)")
    fig.text(
        0.054,
        0.112,
        "Adaptive keys added 0.038 µs per request on average. The paired 95% interval ranged from −0.215 to +0.292 µs.",
        fontsize=10,
    )
    return fig


def hybrid():
    fig = page(
        5,
        "Departmental transport",
        "When should departments resume a session?",
        "The 90-tree model crossed the same five authenticated links under the matched schedules. Plaintext is a local control.",
        "Source: transport.csv. The PSK arms verified 1,700 resumptions. Handshake measurements exclude TCP establishment.",
    )
    s = (
        pd.read_csv(BASE / "transport.csv")
        .groupby("arm")
        .mean(numeric_only=True)
        .loc[ARMS]
    )
    d = s[
        [
            "seconds",
            "wire_bytes",
            "full_ms",
            "resumed_ms",
            "write_ms",
            "read_ms",
            "rss_mb",
        ]
    ].copy()
    d["wire_bytes"] /= 1e6
    d.columns = ["Fit s", "MB", "Full ms", "PSK ms", "Write ms", "Read ms", "RSS MB"]
    d.index = [
        "S0   Plain",
        "S1   Classical",
        "S2   Lattice",
        "A1   Fresh hybrid",
        "A2   Persistent",
        "A3   Resumed",
        "B1   Persistent",
        "B2   Resumed",
    ]
    table(
        fig,
        4,
        "Complete delivery, handshake wall time and TLS call CPU",
        d.rename_axis("Connection").reset_index(),
        0.778,
        0.304,
    )
    for i, (field, title, scale) in enumerate(
        [
            ("seconds", "A   Complete training (s)", 1),
            ("wire_bytes", "B   Wire volume (MB)", 1e-6),
        ]
    ):
        ax = panel(fig, [0.084 + 0.47 * i, 0.176, 0.39, 0.21], title)
        order = ["A1", "A2", "B1", "A3", "B2"]
        bars = ax.bar(
            order,
            s.loc[order, field] * scale,
            color=[ORANGE, NAVY, TEAL, NAVY, TEAL],
            width=0.7,
        )
        ax.bar_label(bars, fmt="%.3f" if not i else "%.2f", padding=3, fontsize=9)
        ax.set_ylim(0, ax.get_ylim()[1] * 1.15)
    fig.text(
        0.054,
        0.103,
        "Keep hybrid TLS open and verify resumption on reconnect. Both key policies used the same departmental TLS configuration.",
        size=9.6,
    )
    return fig


def build():
    DEST.mkdir(exist_ok=True)
    m = (
        pd.read_csv(BASE / "models.csv")
        .query("window=='full'")
        .groupby("name")
        .mean(numeric_only=True)
        .loc[["Central", *ORDER]]
    )
    with PdfPages(
        DEST / "FLMAIDS_results.pdf",
        metadata={"Title": "FLMAIDS | Matched results", "CreationDate": None},
    ) as book:
        for name, draw in [
            ("detection", lambda: detection(m)),
            ("scenarios", lambda: scenarios(m)),
            ("costs", lambda: costs(m)),
            ("employee", gate),
            ("transport", hybrid),
        ]:
            fig = draw()
            book.savefig(fig)
            fig.savefig(DEST / (name + ".png"), dpi=320)
            fig.savefig(DEST / (name + ".pdf"), metadata={"CreationDate": None})
            plt.close(fig)


if __name__ == "__main__":
    build()
