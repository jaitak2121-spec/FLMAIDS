"""Seed-level inference. Exact paired sign-flip tests for predeclared outcomes."""

from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

D = Path("docs/paper")
DETECT = [
    "accuracy",
    "balanced",
    "precision",
    "recall",
    "f1",
    "pr_auc",
    "ap",
    "roc_auc",
    "fpr",
    "tp",
    "tn",
    "fp",
    "fn",
]


def estimate(a):
    x = np.asarray(a, float)
    assert len(x) > 1 and np.isfinite(x).all()
    m = x.mean()
    sd = x.std(ddof=1)
    h = t.ppf(0.975, len(x) - 1) * sd / np.sqrt(len(x))
    return {
        "n": len(x),
        "mean": m,
        "sd": sd,
        "median": np.median(x),
        "p95": np.percentile(x, 95),
        "low": m - h,
        "high": m + h,
    }


def paired(x):
    z = np.asarray(x, float)
    assert len(z) == 10
    ref = abs(z.sum())
    signs = np.asarray(list(product([-1, 1], repeat=len(z))))
    return np.mean(abs(signs @ z) >= ref - 1e-12)


def summarize(frame, col, metrics, pairs, layer):
    result = []
    assert not frame.duplicated(["seed", col]).any()
    for key in metrics:
        wide = frame.pivot(index="seed", columns=col, values=key)
        for a, b in [(a, None) for a in wide] + pairs:
            if wide[a].isna().all() or (b and wide[b].isna().all()):
                continue
            x = wide[a] if not b else wide[a] - wide[b]
            assert len(x) == 10 and x.notna().all()
            record = dict(
                layer=layer,
                group=a if not b else a + " minus " + b,
                metric=key,
                **estimate(x),
            )
            if (
                b
                and key in ["balanced", "seconds", "mean_us"]
                and (
                    layer == "models"
                    or (a, b) in [("B1", "A2"), ("B2", "A3"), ("E6", "E5")]
                )
            ):
                record["p_flip"] = paired(x)
            result.append(record)
    return result


def run():
    m = pd.read_csv(D / "models.csv")
    s = pd.read_csv(D / "transport.csv")
    a = pd.read_csv(D / "access.csv")
    c = pd.read_csv(D / "components.csv")
    results = []
    for window, layer in [("full", "models"), ("february_on", "sensitivity")]:
        results.extend(
            summarize(
                m[m.window == window],
                "name",
                DETECT
                + (
                    [
                        "seconds",
                        "model_bytes",
                        "payload",
                        "rss_mb",
                        "delta_mb",
                        "infer_ms",
                    ]
                    if layer == "models"
                    else []
                ),
                [
                    ("Bagging", "Cyclic"),
                    ("Selected", "Bagging"),
                    ("Selected", "Cyclic"),
                    ("Selected", "Central"),
                ],
                layer,
            )
        )
    s["resume_minus_full_ms"] = s.resumed_ms - s.full_ms
    results.extend(
        summarize(
            s,
            "arm",
            [
                "seconds",
                "cpu_s",
                "cpu_pct",
                "rss_mb",
                "full_ms",
                "resumed_ms",
                "resume_minus_full_ms",
                "write_ms",
                "read_ms",
                "wire_bytes",
                "payload_bytes",
                "extra_bytes",
                "model_bytes",
                "aggregate_s",
                "transfer_s",
                "accuracy",
                "balanced",
                "precision",
                "recall",
                "f1",
                "pr_auc",
                "roc_auc",
                "fpr",
            ],
            [
                ("B1", "A2"),
                ("B2", "A3"),
                ("A3", "A1"),
                ("A3", "A2"),
                ("B2", "B1"),
                ("A2", "S0"),
            ],
            "transport",
        )
    )
    results.extend(
        summarize(
            a,
            "policy",
            [
                "mean_us",
                "median_us",
                "p95_us",
                "enforcement_us",
                "challenges",
                "benign_challenges",
                "tp",
                "fp",
                "fn",
                "tier1",
                "tier2",
                "tier3",
                "tier4",
            ],
            [("E6", "E5"), ("E5", "static")],
            "employee",
        )
    )
    c = c.groupby(["method", "seed"], as_index=False).mean(numeric_only=True)
    results.extend(
        summarize(c, "method", [k for k in c if k.endswith("_us")], [], "components")
    )
    z = pd.DataFrame(results)
    mask = z.p_flip.notna()
    z.loc[mask, "p_bonferroni"] = (z.loc[mask, "p_flip"] * mask.sum()).clip(upper=1)
    z.to_csv(D / "summary.csv", index=False)
    print(z[mask].round(5).to_string(index=False))
    for frame, key, cols in [
        (
            m.query("window=='full'"),
            "name",
            DETECT + ["seconds", "infer_ms", "rss_mb", "model_bytes", "payload"],
        ),
        (
            s,
            "arm",
            [
                "seconds",
                "full_ms",
                "resumed_ms",
                "write_ms",
                "read_ms",
                "wire_bytes",
                "cpu_pct",
                "rss_mb",
            ],
        ),
        (a, "policy", ["mean_us", "challenges", "benign_challenges", "tp", "fp", "fn"]),
    ]:
        print(frame.groupby(key)[cols].mean().round(6).to_string())
    latex(z)


def latex(z):
    rows = []
    for label, groups, cols in [
        (
            "models",
            ["Central", "Cyclic", "Bagging", "Selected"],
            [
                ("accuracy", "Acc.", 100),
                ("balanced", "BA", 100),
                ("precision", "P", 100),
                ("recall", "R", 100),
                ("f1", "F1", 100),
                ("seconds", "Fit s", 1),
                ("model_bytes", "kB", 0.001),
            ],
        ),
        (
            "transport",
            ["S0", "S1", "S2", "A1", "A2", "A3", "B1", "B2"],
            [
                ("seconds", "FL s", 1),
                ("wire_bytes", "MB", 1e-6),
                ("full_ms", "Full ms", 1),
                ("resumed_ms", "PSK ms", 1),
                ("write_ms", "Write ms", 1),
                ("read_ms", "Read ms", 1),
            ],
        ),
        (
            "employee",
            ["static", "E5", "E6"],
            [
                ("mean_us", r"$\mu$s", 1),
                ("tp", "Denied", 1),
                ("fp", "False denials", 1),
                ("benign_challenges", "Benign prompts", 1),
            ],
        ),
    ]:
        rows += [
            "% " + label,
            r"\begin{tabular}{l" + "r" * len(cols) + "}",
            r"\hline",
            "Arm & " + " & ".join(k for _, k, _ in cols) + r" \\ \hline",
        ]
        for g in groups:
            vals = []
            for key, _, scale in cols:
                value = z[(z.layer == label) & (z.group == g) & (z.metric == key)]
                vals.append(
                    "--" if value.empty else f"{scale * value.iloc[0]['mean']:.2f}"
                )
            rows.append(g + " & " + " & ".join(vals) + r" \\")
        rows += [r"\hline\end{tabular}", ""]
    (D / "tables.tex").write_text("\n".join(rows))


if __name__ == "__main__":
    run()
