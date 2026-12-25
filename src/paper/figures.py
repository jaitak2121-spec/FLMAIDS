"""Generate paper figures using public aggregate rows only."""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

from src.paper.stats import D

NAVY = "#123654"
BLUE = "#2777A8"
GREEN = "#087D70"
GOLD = "#C56223"
COL = [NAVY, GOLD, BLUE, GREEN]
ORDER = ["Central", "Cyclic", "Bagging", "Selected"]
plt.rcParams.update(
    {
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "pdf.fonttype": 42,
        "axes.labelcolor": NAVY,
        "text.color": NAVY,
        "axes.edgecolor": "#b4c5cc",
    }
)


def save(fig, name, title, note):
    fig.suptitle(title, x=0.05, y=0.98, ha="left", fontsize=13, weight="bold")
    fig.text(0.05, 0.025, note, fontsize=8)
    fig.tight_layout(rect=(0.015, 0.075, 0.985, 0.92))
    for ext in ["png", "pdf"]:
        fig.savefig(
            D / f"{name}.{ext}",
            dpi=320,
            metadata={"CreationDate": None} if ext == "pdf" else None,
        )
    plt.close(fig)


def dots(ax, frame, key, col, names, scale=1):
    for i, g in enumerate(names):
        a = frame[frame[key] == g].sort_values("seed")[col].values * scale
        color = COL[i % 4]
        ax.scatter(
            i + np.linspace(-0.12, 0.12, len(a)), a, color=color, s=14, alpha=0.42
        )
        ax.errorbar(i, a.mean(), yerr=a.std(ddof=1), fmt="D", capsize=4, color=color)
    ax.set_xticks(range(len(names)), names)
    ax.set_xlim(-0.45, len(names) - 0.55)
    ax.grid(axis="y", alpha=0.22)
    ax.ticklabel_format(useOffset=False, axis="y")


def models(m):
    for col, unit, title, scale in [
        (
            "accuracy",
            "Accuracy (%)",
            "Ordinary accuracy on naturally imbalanced days",
            100,
        ),
        (
            "balanced",
            "Balanced accuracy (%)",
            "Equal weight for malicious and benign detection",
            100,
        ),
        (
            "seconds",
            "Fit and aggregation (s)",
            "Training cost at the locked budgets",
            1,
        ),
        ("model_bytes", "Serialized size (kB)", "XGBoost model storage", 0.001),
        (
            "rss_mb",
            "Peak resident memory (MB)",
            "Training process memory including the harness",
            1,
        ),
        (
            "infer_ms",
            "Batch prediction (ms)",
            "Inference over 84,029 test account-days",
            1,
        ),
    ]:
        fig, ax = plt.subplots(figsize=(6.8, 3.65))
        dots(ax, m, "name", col, ORDER, scale)
        ax.set_ylabel(unit)
        save(
            fig,
            col,
            title,
            "Ten seeds per model. Diamonds show mean ± SD. Points show individual seeds.",
        )
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.8), sharey=True)
    for ax, col in zip(axes, ["precision", "recall", "f1"], strict=True):
        dots(ax, m, "name", col, ORDER, 100)
        ax.set_title(col.capitalize() + " (%)")
        ax.tick_params(axis="x", labelrotation=28)
    save(
        fig,
        "detection",
        "Detection at validation-selected cutoffs",
        "Each point is one seed. Diamonds show mean ± SD. All seeds are included.",
    )
    fig, axes = plt.subplots(1, 4, figsize=(9, 3.3))
    for name, ax in zip(ORDER, axes, strict=True):
        v = m[m.name == name][["tn", "fp", "fn", "tp"]].mean().values.reshape(2, 2)
        ax.imshow(v / v.sum(1)[:, None], cmap="Blues", vmin=0, vmax=1)
        for (i, j), n in np.ndenumerate(v):
            ax.text(
                j,
                i,
                f"{n:,.1f}",
                ha="center",
                va="center",
                color="white" if i == j else NAVY,
            )
        ax.set(
            xticks=[0, 1],
            yticks=[0, 1],
            xticklabels=["Benign", "Attack"],
            yticklabels=["Benign", "Attack"] if name == "Central" else ["", ""],
            title=name,
        )
    save(
        fig,
        "confusion",
        "Mean confusion matrices",
        "Rows are actual classes, columns are predictions. Shading is row-normalized. Cells are mean counts.",
    )


def search():
    z = pd.read_csv(D / "screen.csv").query("rule=='F1'")
    full = pd.read_csv(D / "frontier.csv")
    lock = json.loads((D / "lock.json").read_text())
    z["depth"] = z.idx.map(lambda i: lock["configuration"]["grid"][i][2])
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, frame, col, label in [
        (axes[0], z, "features", "Features"),
        (axes[1], z, "trees", "Trees"),
    ]:
        ax.scatter(
            frame[col],
            frame.seconds,
            c=frame.depth,
            cmap="viridis",
            s=42,
            edgecolors="white",
        )
        ax.set(xlabel=label, ylabel="Fit time (s)")
        ax.grid(alpha=0.18)
    save(
        fig,
        "features",
        "Screening cost by input width and tree budget",
        "Two-seed means. Other parameters vary across candidates. Dark to light indicates depth 3 to 6.",
    )
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.scatter(z.trees, 100 * z.balanced, s=48, color=BLUE)
    ax.set(xlabel="Trees", ylabel="Validation balanced accuracy (%)")
    ax.grid(alpha=0.22)
    save(
        fig,
        "trees",
        "Budget and validation performance",
        "Each point is a two-seed configuration mean at F1 calibration. Depth, features and weights vary.",
    )
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    for r in full.itertuples():
        chosen = r.idx == lock["idx"] and r.rule == lock["rule"]
        ax.scatter(
            r.seconds,
            r.balanced * 100,
            s=r.model_bytes / 1100,
            marker="*" if chosen else "o",
            c=GOLD if chosen else GREEN if r.pareto else "#a5b6c4",
            edgecolors="white",
        )
    best = full.sort_values(["seconds", "balanced"], ascending=[True, False])
    best = best[best.balanced > best.balanced.cummax().shift(fill_value=0)]
    ax.plot(best.seconds, best.balanced * 100, ls="--", lw=1, color=NAVY, zorder=0)
    ax.set(xlabel="Mean training time (s)", ylabel="Validation balanced accuracy (%)")
    ax.grid(alpha=0.18)
    save(
        fig,
        "pareto",
        "Validation trade-offs across repeated finalists",
        "Line shows 2D frontier. Green marks multi-objective frontier. Star marks selection. Area scales with size.",
    )
    h = pd.read_csv(D / "learning.csv")
    fig, ax = plt.subplots(figsize=(7, 4))
    for i, (method, idx) in enumerate(
        [
            ("XGBoost", 0),
            ("FedXgbCyclic", 0),
            ("FedXgbBagging", 0),
            ("FedXgbBagging", lock["idx"]),
        ]
    ):
        a = (
            h[(h.method == method) & (h.idx == idx)]
            .groupby("trees")
            .val_ap.agg(["mean", "std"])
        )
        ax.plot(
            a.index,
            a["mean"],
            color=COL[i],
            label=ORDER[i],
            marker=".",
            ls="--" if i == 3 else "-",
        )
        ax.fill_between(
            a.index,
            (a["mean"] - a["std"]).clip(0),
            (a["mean"] + a["std"]).clip(upper=1),
            color=COL[i],
            alpha=0.1,
        )
    ax.legend(ncol=2, loc="lower right")
    ax.set(
        xlabel="Total trained trees",
        ylabel="Raw validation average precision",
        ylim=(0, 1.03),
    )
    ax.grid(alpha=0.2)
    save(
        fig,
        "learning",
        "Validation learning curves",
        "Mean ± SD at logged checkpoints. Five trees per Bagging round and one per Cyclic step.",
    )


def security():
    s = pd.read_csv(D / "transport.csv")
    a = pd.read_csv(D / "access.csv")
    for key, title, unit, name, scale in [
        (
            "seconds",
            "Hybrid delivery under matched connection schedules",
            "Training and delivery (s)",
            "security",
            1,
        ),
        (
            "wire_bytes",
            "Communication including handshake and framing",
            "Traffic (MB)",
            "traffic",
            1e-6,
        ),
        (
            "rss_mb",
            "Peak combined client and server memory",
            "Peak RSS (MB)",
            "secure_memory",
            1,
        ),
    ]:
        fig, ax = plt.subplots(figsize=(7, 3.7))
        dots(ax, s, "arm", key, ["S0", "S1", "S2", "A1", "A2", "B1", "A3", "B2"], scale)
        ax.set_ylabel(unit)
        save(
            fig,
            name,
            title,
            "A2/B1 persistent and A3/B2 resumed. Diamonds show mean ± SD over ten seeds.",
        )
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.5))
    for ax, k, title in zip(
        axes,
        ["full_ms", "resumed_ms"],
        ["Initial full (ms)", "Verified PSK (ms)"],
        strict=True,
    ):
        dots(ax, s, "arm", k, ["A3", "B2"])
        ax.set_title(title)
    save(
        fig,
        "handshake",
        "Server-side handshake latency",
        "Per-seed means within reconnect runs. Separate scales. These are handshake times only.",
    )
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.6))
    for ax, k, title in zip(
        axes,
        ["tp", "fp", "benign_challenges"],
        ["Malicious days denied", "False denials", "Benign challenges"],
        strict=True,
    ):
        dots(ax, a, "policy", k, ["static", "E5", "E6"])
        ax.set_title(title)
    save(
        fig,
        "access",
        "Effects of simulated employee enforcement",
        "Static allows all. E5 and E6 share decisions with fixed and derived keys respectively. Ten seeds.",
    )


def architecture():
    lock = json.loads((D / "lock.json").read_text())
    n = lock["selected"]["trees"]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.set(xlim=(0, 12), ylim=(0, 6))
    ax.axis("off")

    def box(x, y, w, text, color):
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                1.06,
                boxstyle="round,pad=0.045,rounding_size=.12",
                facecolor=color,
                edgecolor="none",
            )
        )
        ax.text(
            x + w / 2,
            y + 0.53,
            text,
            ha="center",
            va="center",
            color="white",
            fontsize=9,
            linespacing=1.35,
        )

    def line(x, y, z, t, both=False):
        ax.annotate(
            "",
            (z, t),
            (x, y),
            arrowprops={
                "arrowstyle": "<->" if both else "->",
                "lw": 1.4,
                "color": NAVY,
            },
        )

    ax.text(0.12, 5.6, "L2    TRUSTED FEDERATED TRAINING", color=BLUE, weight="bold")
    box(0.15, 4, 3, "Five department shards\nLocal account histories", NAVY)
    box(4.15, 4, 3.6, "Parallel XGBoost clients\nOne tree each per round", BLUE)
    box(8.75, 4, 3.1, f"Trusted aggregator\n{n // 5} rounds · {n} trees", NAVY)
    line(3.2, 4.53, 4.08, 4.53)
    line(7.8, 4.53, 8.68, 4.53, True)
    ax.text(
        8,
        3.52,
        "Hybrid mutual TLS 1.3  ·  PSK on reconnect  ·  no early data",
        fontsize=9,
        ha="center",
    )
    ax.plot([0.15, 11.85], [3, 3], color="#aabfc8", lw=1)
    ax.text(0.12, 2.57, "L1    EMPLOYEE ACCESS SIMULATION", color=GREEN, weight="bold")
    box(0.15, 1, 3, "Day-end model score\nLocal account", NAVY)
    box(4.15, 1, 3.6, "Calibrated risk + EWMA\nValidation cutoff", GREEN)
    box(8.75, 1, 3.1, "Allow · Monitor\nStep-up · Deny", GREEN)
    line(3.2, 1.53, 4.08, 1.53)
    line(7.8, 1.53, 8.68, 1.53)
    ax.text(
        6,
        0.39,
        "E5 uses fixed session encryption. E6 derives keys at tiers 2 and 3.",
        ha="center",
    )
    save(
        fig,
        "architecture",
        "FLMAIDS  |  Model delivery and employee decisions",
        "The local client applies the delivered ensemble. Employee risk never changes departmental TLS.",
    )


if __name__ == "__main__":
    models(pd.read_csv(D / "models.csv").query("window=='full'"))
    search()
    security()
    architecture()
