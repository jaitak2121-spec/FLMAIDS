"""Publish statistics, figures and the paper table from aggregate measurements."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.paper.blend import ARMS, DEST, SEEDS, check
from src.paper.stats import estimate

LABELS = ["A · persistent", "A · PSK", "B · persistent", "B · PSK"]


def summary(*, write=True):
    detection, _ = check()
    tls = pd.read_csv(DEST / "transport.csv")
    access = pd.read_csv(DEST / "access.csv")
    assert len(tls) == 40 and not tls.duplicated(["seed", "arm"]).any()
    assert tls.identical.all() and tls.full_n.eq(30).all()
    assert (tls.resumed_n == 870 * tls.arm.isin(["A3", "B2"])).all()
    for field in ("payload_bytes", "model_bytes"):
        assert tls.groupby("seed")[field].nunique().eq(1).all()
    assert len(access) == 20 and not access.duplicated(["seed", "policy"]).any()
    for field in ["tp", "fp", "fn"]:
        assert (access[field] == access.seed.map(detection[field])).all()
    for arm in ARMS:
        assert sorted(tls.loc[tls.arm == arm, "seed"]) == SEEDS
    for policy in ("E5", "E6"):
        assert sorted(access.loc[access.policy == policy, "seed"]) == SEEDS

    tls["wire_MB"] = tls.wire_bytes / 1e6
    rows = [
        {"group": "Blend", "metric": key, **estimate(detection[key])}
        for key in [
            "accuracy",
            "balanced",
            "precision",
            "recall",
            "f1",
            "pr_auc",
            "roc_auc",
            "fpr",
            "tp",
            "fp",
            "fn",
        ]
    ]
    for frame, keys, col, pairs in [
        (
            tls,
            ["seconds", "wire_MB", "full_ms", "resumed_ms", "rss_mb"],
            "arm",
            [("B1", "A2"), ("B2", "A3"), ("A3", "A2"), ("B2", "B1")],
        ),
        (
            access,
            ["mean_us", "fp", "tp", "benign_challenges"],
            "policy",
            [("E6", "E5")],
        ),
    ]:
        for key in keys:
            wide = frame.pivot(index="seed", columns=col, values=key)
            for a, b in [(a, None) for a in wide] + pairs:
                x = wide[a] if b is None else wide[a] - wide[b]
                if x.notna().any():
                    rows.append(
                        {
                            "group": a if b is None else f"{a} minus {b}",
                            "metric": key,
                            **estimate(x),
                        }
                    )
    calculated = pd.DataFrame(rows)
    if write:
        calculated.to_csv(DEST / "summary.csv", index=False)
    else:
        pd.testing.assert_frame_equal(
            calculated, pd.read_csv(DEST / "summary.csv"), check_exact=False, atol=1e-12
        )
    return detection, tls, access


def figures(detection, tls, access):
    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    for ax, data, keys, group, labels, title, unit in [
        (
            axes[0, 0],
            detection.assign(metric="Blend"),
            ["balanced", "precision", "recall", "f1"],
            "metric",
            ["Balanced acc.", "Precision", "Recall", "F1"],
            "Detection at the frozen F2 cutoff",
            "%",
        ),
        (
            axes[0, 1],
            tls,
            ["seconds"],
            "arm",
            LABELS,
            "Complete FL training",
            "Seconds",
        ),
        (axes[1, 0], tls, ["wire_MB"], "arm", LABELS, "Transport volume", "MB per fit"),
        (
            axes[1, 1],
            access,
            ["mean_us"],
            "policy",
            ["E5 · Fixed", "E6 · Derived"],
            "Employee request replay",
            "µs per request",
        ),
    ]:
        series = (
            [data[k] * 100 for k in keys]
            if group == "metric"
            else [
                data.loc[data[group] == a, keys[0]]
                for a in (ARMS if group == "arm" else ("E5", "E6"))
            ]
        )
        for i, x in enumerate(series):
            c = "#186b82" if i < len(series) / 2 else "#b05224"
            ax.scatter(
                i + np.linspace(-0.12, 0.12, len(x)), x, s=16, alpha=0.4, color=c
            )
            ax.errorbar(i, x.mean(), yerr=x.std(), fmt="D", capsize=4, color=c)
        ax.set_xticks(range(len(labels)), labels, fontsize=8)
        ax.set(title=title, ylabel=unit)
        ax.grid(axis="y", alpha=0.2)
        ax.spines[["right", "top"]].set_visible(False)
    fig.suptitle("FLMAIDS · Locked 900-tree blend", fontweight="bold")
    fig.text(
        0.08,
        0.015,
        "Ten matched seeds. Diamonds show mean ± sample SD. Dots show seeds. Employee requests are simulated.",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.035, 1, 0.96))
    for ext in ("png", "pdf"):
        fig.savefig(
            DEST / f"comparison.{ext}",
            dpi=320,
            metadata={"CreationDate": None} if ext == "pdf" else None,
        )
    plt.close(fig)


def paper(tls, access):
    result = tls.groupby("arm").mean(numeric_only=True)
    employee = access.groupby("policy").mean(numeric_only=True)
    lines = [
        r"\begin{tabular}{lrrrr}",
        r"\hline",
        r"Arm & FL s & MB & PSK ms & Access $\mu$s \\ \hline",
    ]
    for arm in ARMS:
        row = result.loc[arm]
        latency = employee.loc["E5" if arm.startswith("A") else "E6", "mean_us"]
        psk = "--" if pd.isna(row.resumed_ms) else f"{row.resumed_ms:.3f}"
        lines.append(
            f"{arm} & {row.seconds:.2f} & {row.wire_MB:.2f} & {psk} & {latency:.2f}"
            + r" \\"
        )
    lines.extend([r"\hline", r"\end{tabular}"])
    (DEST / "table.tex").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    det, tls, access = summary()
    figures(det, tls, access)
    paper(tls, access)
