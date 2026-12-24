"""Rebuild public summaries and figures from aggregate CSVs only."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t

D = Path("docs/final")
KEYS = [
    "accuracy",
    "balanced",
    "precision",
    "recall",
    "f1",
    "pr_auc",
    "ap",
    "roc_auc",
    "fpr",
    "fp",
    "fn",
    "tp",
]
L2 = [
    "seconds",
    "wire_MB",
    "extra_kB",
    "full_ms",
    "resumed_ms",
    "write_ms",
    "read_ms",
    "payload_bytes",
    "model_bytes",
]
L1 = ["mean_us", "enforcement_us", "fp", "tp", "fn", "challenges", "benign_challenges"]


def summary(x):
    x = x.dropna()
    n = len(x)
    if n < 2:
        raise ValueError("Need at least two matched seeds")
    m, s = x.mean(), x.std(ddof=1)
    h = t.ppf(0.975, n - 1) * s / np.sqrt(n)
    return {"n": n, "mean": m, "sd": s, "low": m - h, "high": m + h}


def stats(frame, keys, comparisons):
    if frame.duplicated(["seed", "group"]).any():
        raise ValueError("duplicate measurement")
    rows = []
    for key in keys:
        wide = frame.pivot(index="seed", columns="group", values=key)
        for a, b in [(a, None) for a in wide] + comparisons:
            if b is None:
                x = wide[a]
            else:
                x = wide[a] - wide[b]
                if x.count() != max(wide[a].count(), wide[b].count()) and x.count():
                    raise ValueError("incomplete pair")
            if x.count():
                rows.append(
                    dict(
                        group=a if b is None else a + " minus " + b,
                        metric=key,
                        **summary(x),
                    )
                )
    return pd.DataFrame(rows)


def plot(data, keys, labels, units, name, title, source):
    fig, axes = plt.subplots(1, len(keys), figsize=(9, 3.8), squeeze=False)
    for ax, key, unit in zip(axes[0], keys, units, strict=True):
        for i, (g, label, color) in enumerate(labels):
            vals = data.loc[data.group == g, key].dropna().to_numpy()
            if not len(vals):
                continue
            if "%" in unit:
                vals = 100 * vals
            ax.scatter(
                i + np.linspace(-0.10, 0.10, len(vals)),
                vals,
                color=color,
                s=18,
                alpha=0.45,
            )
            ax.errorbar(
                i,
                vals.mean(),
                yerr=vals.std(ddof=1),
                fmt="D",
                color=color,
                capsize=5,
                lw=2,
            )
        ax.set_xticks(range(len(labels)), [a[1] for a in labels], fontsize=9)
        ax.set_xlim(-0.5, len(labels) - 0.5)
        ax.set_title(unit, fontsize=11, loc="left")
        ax.grid(axis="y", alpha=0.22)
        ax.spines[["top", "right"]].set_visible(False)
        ax.ticklabel_format(useOffset=False, axis="y")
    fig.suptitle(title, fontsize=14, fontweight="bold", x=0.08, ha="left")
    fig.text(
        0.08,
        0.035,
        source + "   •   Points show seeds, diamonds show means ± 1 SD.",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.99))
    for ext in ("png", "svg"):
        fig.savefig(
            D / (name + "." + ext),
            dpi=300,
            metadata={"Date": None} if ext == "svg" else None,
        )
    plt.close(fig)


def main():
    plt.rcParams["svg.hashsalt"] = "flmaids-final"
    m = pd.read_csv(D / "model_seeds.csv")
    m["group"] = m.trees.astype(str)
    shared = m[m.seed.isin(m.loc[m.trees == 900, "seed"])]
    paired = stats(shared, KEYS, [("900", "120")])
    pd.concat([stats(m, KEYS, []), paired[paired.group == "900 minus 120"]]).to_csv(
        D / "final_model_comparison.csv", index=False
    )
    w = pd.read_csv(D / "transport_seeds.csv")
    assert w.identical.all() and w.groupby("seed").payload_bytes.nunique().eq(1).all()
    assert set(m[m.trees == 120].seed) == set(w.seed)
    w["group"] = w.arm + np.where(w.resume, " PSK", "")
    w["wire_MB"] = w.wire_bytes / 1e6
    w["extra_kB"] = (w.wire_bytes - w.payload_bytes) / 1000
    for k in ["write", "read"]:
        w[k + "_ms"] = (w[k + "_ns"] / 1e6).where(w.arm != "plain")
    pairs = [("B", "A"), ("B PSK", "A PSK"), ("A PSK", "A"), ("B PSK", "B")]
    tables = [stats(w, L2, pairs).assign(layer="L2", trees=120)]
    for arm in ["A PSK", "B PSK"]:
        sub = w[w.group == arm]
        tables.append(
            pd.DataFrame(
                [
                    dict(
                        layer="L2",
                        trees=120,
                        group=arm,
                        metric="resumed_minus_full_ms",
                        **summary(sub.resumed_ms - sub.full_ms),
                    )
                ]
            )
        )
    a = pd.read_csv(D / "access_seeds.csv").rename(columns={"policy": "group"})
    for n, frame in a.groupby("trees"):
        tables.append(
            stats(frame, L1, [("E6", "E5"), ("E5", "static")]).assign(
                layer="L1", trees=n
            )
        )
    old = pd.read_csv("docs/team/transport.csv").query("model == 'Blend'").copy()
    old["group"] = old.arm
    old["wire_MB"] = old.wire_bytes / 1e6
    old["extra_kB"] = (old.wire_bytes - old.payload_bytes) / 1000
    tables.append(
        stats(
            old,
            ["seconds", "wire_MB", "extra_kB", "full_ms", "resumed_ms"],
            [("BlendPSK", "Blend")],
        ).assign(layer="L2 archived", trees=900)
    )
    pd.concat(tables).to_csv(D / "final_security_comparison.csv", index=False)
    blue, orange = "#005e92", "#b64a11"
    labs = [
        ("A", "A", blue),
        ("B", "B", orange),
        ("A PSK", "A · PSK", blue),
        ("B PSK", "B · PSK", orange),
    ]
    source = f"New 120-tree trials, n = {w.seed.nunique()} per arm."
    plot(
        w,
        ["seconds"],
        labs,
        ["FL wall time (s)"],
        "execution",
        "Training and delivery on loopback",
        source,
    )
    plot(
        w,
        ["wire_MB", "extra_kB"],
        labs,
        ["Total (MB)", "Above payload (kB)"],
        "communication",
        "Cost of reconnecting each round",
        source,
    )
    plot(
        w[w.resume],
        ["full_ms", "resumed_ms"],
        labs[2:],
        ["First connection (ms)", "Verified reuse (ms)"],
        "handshake",
        "Server handshake latency within reconnect trials",
        source,
    )
    plot(
        m,
        ["accuracy", "balanced", "f1"],
        [
            (str(n), f"{n} trees\nn = {len(g)}", c)
            for (n, g), c in zip(m.groupby("trees"), [blue, orange])
        ],
        ["Accuracy (%)", "Balanced accuracy (%)", "F1 (%)"],
        "accuracy",
        "Detection at frozen validation cutoffs · identical under A and B",
        "120 new / 900 archived predictions rescored.",
    )
    sweep = D / "validation_sweep.csv"
    if sweep.exists():
        frame = pd.read_csv(sweep)
        fig, ax = plt.subplots(figsize=(8, 4.3))
        for seed, g in frame.groupby("seed"):
            ax.plot(g.fit_s, 100 * g.balanced, "o-", alpha=0.45, label=str(seed))
        avg = frame.groupby("trees").mean()
        ax.plot(
            avg.fit_s, 100 * avg.balanced, "D-", color="#113c56", lw=2, label="Mean"
        )
        for trees, r in avg.iterrows():
            ax.annotate(
                str(trees),
                (r.fit_s, 100 * r.balanced),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
            )
        ax.set(
            xlabel="Cumulative local fit and aggregation (s)",
            ylabel="Validation balanced accuracy (%)",
        )
        ax.set_title(
            "Tree budget · validation only · no network", loc="left", fontweight="bold"
        )
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=0.2)
        ax.legend(title="Seed", ncol=4, fontsize=8)
        fig.tight_layout()
        for ext in ["png", "svg"]:
            fig.savefig(
                D / ("budget." + ext),
                dpi=300,
                metadata={"Date": None} if ext == "svg" else None,
            )
        plt.close(fig)
        print(avg[["fit_s", "balanced", "precision", "f1"]])
    for path in D.glob("*.svg"):
        path.write_text(
            "\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n"
        )
    for table in [m, w, a]:
        print(
            table.groupby(["trees", "group"])[
                [k for k in KEYS + L2 + L1[:2] + ["benign_challenges"] if k in table]
            ]
            .mean()
            .round(6)
            .to_string()
        )


if __name__ == "__main__":
    main()
