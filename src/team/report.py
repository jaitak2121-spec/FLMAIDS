"""Only aggregate results leave the private run directory."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import t

from src.team.models import D


def load(name):
    return pd.read_csv(D / (name + ".csv"))


def chart(name, df, key, panels, order, height):
    fig, axes = plt.subplots(
        1, len(panels), figsize=(12, height), layout="constrained", sharey=True
    )
    for ax, (col, title, unit), color in zip(
        axes, panels, ["#185687", "#00816d", "#ae5729"]
    ):
        g = df.groupby(key)[col]
        y = np.arange(len(order))
        mean = g.mean().reindex(order)
        sd = g.std().reindex(order)
        ax.barh(y, mean, height=0.56, color=color, alpha=0.85)
        ax.errorbar(
            mean, y, xerr=sd, linestyle="none", color="#25354a", capsize=2, linewidth=1
        )
        ax.set_yticks(y, order)
        ax.set_title(title, loc="left", fontweight="bold", fontsize=11)
        ax.set_xlabel(unit)
        ax.grid(axis="x", alpha=0.18)
        ax.set_axisbelow(True)
        ax.spines[["right", "top", "left"]].set_visible(False)
    axes[0].invert_yaxis()
    for ext in ["png", "pdf"]:
        fig.savefig(D / (name + "." + ext), dpi=320, bbox_inches="tight")
    plt.close(fig)


def report():
    m = load("models")
    a = load("access")
    b = load("blend_access")
    w = load("transport")
    assert (
        len(m) == 19 * 4 * 3
        and m.groupby(["model", "score", "rule"]).seed.nunique().eq(3).all()
    )
    assert (
        len(w) == 33
        and w.identical.all()
        and w.groupby("arm").seed.nunique().eq(3).all()
    )
    assert w.query("model!='Blend'").groupby("seed").payload_bytes.nunique().eq(1).all()
    assert w.query("arm=='E4'").resumed_n.eq(115).all()
    assert w.query("arm=='BlendPSK'").resumed_n.eq(870).all()
    assert len(a) == 36 and len(b) == 9
    extra = load("model_access")
    assert len(extra) == 57 and extra.tier4.eq(extra.alerts_verified).all()
    for frame in [a, b, m, extra]:
        assert (frame.tp + frame.fn).eq(244).all() and (frame.fp + frame.tn).eq(
            83785
        ).all()
        np.testing.assert_allclose(frame.balanced, (frame.recall + 1 - frame.fpr) / 2)
    for frame in (a, b):
        assert (
            frame.query("policy in ['E5','E6','resumed_gate']")
            .groupby("seed")[["fp", "tp", "challenges"]]
            .nunique()
            .eq(1)
            .all()
            .all()
        )
        assert frame.query("policy!='original' and alerts_verified!=tier4").empty
    w["MB"] = w.wire_bytes / 1e6
    w["protocol_kB"] = (w.wire_bytes - w.payload_bytes) / 1000
    control = m.query("score=='EWMA' and rule=='TNR97'")
    joined = w.merge(
        control[
            [
                "seed",
                "model",
                "threshold",
                "accuracy",
                "balanced",
                "precision",
                "recall",
                "f1",
                "ap",
                "pr_auc",
                "fpr",
                "tn",
                "fp",
                "fn",
                "tp",
            ]
        ],
        on=["model", "seed"],
        validate="many_to_one",
    )
    joined.to_csv(D / "matched.csv", index=False)
    summary = []
    for name, z, keys in [
        ("model", m, ["model", "score", "rule"]),
        ("model_access", extra, ["model"]),
        ("transport", joined, ["arm"]),
        ("access", a, ["policy"]),
        ("blend", b, ["policy"]),
        ("primitive", load("components"), ["method"]),
    ]:
        for idx, g in z.groupby(keys):
            for k in g.select_dtypes("number").columns.difference(["seed", "trial"]):
                x = g[k].dropna()
                if len(x):
                    summary.append(
                        {
                            "study": name,
                            "group": "/".join(idx),
                            "metric": k,
                            "n": len(x),
                            "mean": x.mean(),
                            "sd": x.std(),
                            "median": x.median(),
                            "p95": x.quantile(0.95),
                        }
                    )
    pd.DataFrame(summary).to_csv(D / "statistics.csv", index=False)
    paired = []
    for frame, key, links, metrics in [
        (
            w,
            "arm",
            [
                ("E4", "A1"),
                ("E4", "E3"),
                ("E3", "KEX"),
                ("KEX", "E1"),
                ("E3", "E2"),
                ("E6", "E5"),
                ("BlendPSK", "Blend"),
            ],
            ["seconds", "MB", "cpu_s"],
        ),
        (
            a,
            "policy",
            [
                ("E6", "E5"),
                ("E6", "prior"),
                ("E6", "no_cache"),
                ("E6", "instant"),
                ("E6", "original"),
                ("E6", "AES128"),
            ],
            ["mean_us", "fp", "fn", "benign_challenges"],
        ),
        (
            control,
            "model",
            [("Krish", "FedXgbBagging"), ("Blend", "FedXgbBagging")],
            ["balanced", "f1", "ap"],
        ),
    ]:
        for x, y in links:
            for metric in metrics:
                z = frame.pivot(index="seed", columns=key, values=metric)
                d = z[x] - z[y]
                gap = t.ppf(0.975, len(d) - 1) * d.sem()
                paired.append(
                    {
                        "study": key,
                        "contrast": x + " minus " + y,
                        "metric": metric,
                        "mean": d.mean(),
                        "sd": d.std(),
                        "low": d.mean() - gap,
                        "high": d.mean() + gap,
                    }
                )
    pd.DataFrame(paired).to_csv(D / "paired.csv", index=False)
    names = [
        "XGBoost",
        "MLP",
        "FedAvg",
        "FedProx",
        "FedYogi",
        "FedAdam",
        "FedNova",
        "Autoencoder",
        "BenignAE",
        "FedTree",
        "FedXgbCyclic",
        "FedXgbBagging",
        "Krish",
        "Blend",
    ]
    chart(
        "detection",
        control,
        "model",
        [
            ("accuracy", "Natural accuracy", "Fraction"),
            ("balanced", "Balanced accuracy", "Fraction"),
            ("ap", "Average precision", "Fraction"),
        ],
        names,
        6,
    )
    chart(
        "connections",
        w,
        "arm",
        [
            ("seconds", "Training and delivery", "Seconds"),
            ("MB", "Traffic", "MB"),
            ("protocol_kB", "Beyond model payload", "kB"),
        ],
        ["E0", "E1", "E2", "KEX", "A1", "E3", "E4", "E5", "E6"],
        4.8,
    )
    chart(
        "gate",
        a,
        "policy",
        [
            ("mean_us", "Policy and record", "µs per request"),
            ("fp", "Benign denials", "Days"),
            ("benign_challenges", "Benign prompts", "Days"),
        ],
        [
            "prior",
            "cooldown",
            "instant",
            "no_cache",
            "AES128",
            "E5",
            "E6",
            "resumed_gate",
        ],
        4.5,
    )
    chart(
        "sessions",
        w,
        "arm",
        [
            ("full_n", "Full handshakes", "Count"),
            ("resumed_n", "Verified resumptions", "Count"),
            ("MB", "Traffic", "MB"),
        ],
        ["A1", "E3", "E4", "Blend", "BlendPSK"],
        3.2,
    )
    f1 = m.query("score=='EWMA' and rule=='F1'")
    data = []
    for label, frame in [
        ("97% validation specificity", control),
        ("Validation F1", f1),
    ]:
        data.extend(
            [
                "## " + label,
                "",
                "| Model | Acc % | BA % | Precision % | Recall % | F1 % | AP % | FPR % | Fit s | Payload MB |",
                "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for name in names:
            g = frame[frame.model == name]
            fields = []
            for k in [
                "accuracy",
                "balanced",
                "precision",
                "recall",
                "f1",
                "ap",
                "fpr",
                "seconds",
                "payload_mb",
            ]:
                vs = g[k] * (1 if k in ["seconds", "payload_mb"] else 100)
                fields.append(f"{vs.mean():.3f} ± {vs.std():.3f}")
            data.append("| " + " | ".join([name, *fields]) + " |")
        data.append("")
    (D / "MODELS.md").write_text(
        "# Matched detection results with EWMA\n\nThree-seed means ± sample SD on the natural test set. AP is average precision. See [methods](REPORT.md) and [per-seed confusion counts](models.csv). Krish is the aligned 120-tree variant. Blend is the higher-budget extension.\n\n"
        + "\n".join(data)
    )
    with (D / "paper.tex").open("w") as out:
        for frame, key, order, cols, labels in [
            (
                control,
                "model",
                names,
                ["balanced", "precision", "recall", "f1", "ap"],
                "BA & P & R & F1 & AP",
            ),
            (
                f1,
                "model",
                ["XGBoost", "FedXgbCyclic", "FedXgbBagging", "Krish", "Blend"],
                ["balanced", "precision", "recall", "f1", "ap"],
                "BA & P & R & F1 & AP",
            ),
            (
                w,
                "arm",
                [
                    "E0",
                    "E1",
                    "E2",
                    "KEX",
                    "A1",
                    "E3",
                    "E4",
                    "E5",
                    "E6",
                    "Blend",
                    "BlendPSK",
                ],
                ["seconds", "MB"],
                "Time (s) & MB",
            ),
            (
                a,
                "policy",
                ["prior", "E5", "E6", "Blend"],
                ["tp", "fp", "benign_challenges", "mean_us"],
                "TP & FP & Prompts (B) & $\\mu$s",
            ),
        ]:
            print(r"\begin{tabular}{l" + "r" * len(cols) + "}", file=out)
            print(key + " & " + labels + r" \\ \hline", file=out)
            for k, line in frame.groupby(key)[cols].mean().loc[order].iterrows():
                print(
                    k + " & " + " & ".join(f"{v:.3f}" for v in line) + r" \\", file=out
                )
            print(r"\end{tabular}", file=out)


if __name__ == "__main__":
    report()
