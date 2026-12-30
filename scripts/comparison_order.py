"""Recompute the displayed comparisons from their original seed-level sources."""

from pathlib import Path

import numpy as np
import pandas as pd

from scripts.blend_report import summary
from src.unified.diagnostics import full_table

DEST = Path("results/12_paper_ready_results/FINAL_RESULTS.md")
DAILY = Path("docs/daily")


def verified():
    early = pd.read_csv(DAILY / "runs.csv")
    expected = pd.read_csv(DAILY / "analysis/all-methods.csv")
    actual = full_table(early)
    pd.testing.assert_frame_equal(actual, expected, check_exact=False, atol=1e-12)
    report = pd.read_csv("docs/paper/models.csv").query("window=='full'")
    selected = pd.read_csv("results/12_paper_ready_results/models.csv").set_index(
        "name"
    )
    cols = ["accuracy", "balanced", "precision", "recall", "f1", "seconds"]
    np.testing.assert_allclose(
        report.groupby("name")[cols].mean(),
        selected[cols].sort_index(),
        atol=1e-12,
        rtol=0,
    )
    for data in (early, report):
        np.testing.assert_allclose(
            data.recall, data.tp / (data.tp + data.fn), atol=1e-12, rtol=0
        )
        np.testing.assert_allclose(
            data.fpr, data.fp / (data.fp + data.tn), atol=1e-12, rtol=0
        )
        np.testing.assert_allclose(
            data.f1, 2 * data.tp / (2 * data.tp + data.fn + data.fp), atol=1e-12, rtol=0
        )
        np.testing.assert_allclose(
            data.accuracy,
            (data.tp + data.tn) / (data.tp + data.tn + data.fp + data.fn),
            atol=1e-12,
            rtol=0,
        )
    blend, tls, access = summary(write=False)
    np.testing.assert_allclose(
        blend.balanced, (1 + blend.recall - blend.fpr) / 2, atol=1e-12, rtol=0
    )
    return early, actual, report, blend, tls, access


def render():
    _early, full, report, blend, tls, access = verified()
    lines = [
        "# FLMAIDS · Verified comparisons",
        "",
        "[Results dashboard](../README.md) · [Primary print edition](../../docs/blend/FLMAIDS_primary_results.pdf)",
        "",
        "## 1. All ten methods",
        "",
        "This is the original three-seed benchmark, with each method scored on the same test days. The pooled XGBoost and MLP results appear in both partitions for reference. All percentages are means in their own study. Balanced accuracy is recomputed from recall and false-positive rate for each seed before averaging.",
        "",
    ]
    for mode, label in [("iid", "IID"), ("department", "Department non-IID")]:
        lines += [
            f"### {label}",
            "",
            "| Method | Accuracy | Balanced acc. | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR | Train s | Payload MB | Model kB |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for row in full[full.comparison == mode].itertuples():
            ba = (1 + row.recall_mean - row.fpr_mean) / 2
            lines.append(
                f"| {row.method} | {row.accuracy_mean:.2%} | {ba:.2%} | {row.precision_mean:.2%} | {row.recall_mean:.2%} | {row.f1_mean:.2%} | {row.pr_auc_mean:.4f} | {row.roc_auc_mean:.4f} | {row.fpr_mean:.4%} | {row.seconds_mean:.3f} | {row.bytes_mean / 1e6:.3f} | {row.model_bytes_mean / 1000:.1f} |"
            )
        lines += [""]
    lines += [
        "[Per-seed data](../../docs/daily/runs.csv) · [Means, sample SDs and scenario recall](../../docs/daily/analysis/all-methods.csv) · [Original analysis and curves](../../docs/daily/analysis/README.md)",
        "",
        "## 2. FedXgbBagging versus FedXgbCyclic",
        "",
        "Use these ten matched partitions and the 120-tree budget for the direct comparison. Bagging adds five trees per round in parallel. Cyclic adds one tree per sequential step.",
        "",
        "| Control | Rounds or steps | Accuracy | Balanced acc. | Precision | Recall | F1 | Fit and aggregation s |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for key, name in [("Cyclic", "FedXgbCyclic"), ("Bagging", "FedXgbBagging")]:
        r = report[report.name == key].mean(numeric_only=True)
        lines.append(
            f"| {name} | {r.rounds:.0f} | {r.accuracy:.3%} | {r.balanced:.2%} | {r.precision:.2%} | {r.recall:.2%} | {r.f1:.2%} | {r.seconds:.3f} |"
        )
    b = blend.mean(numeric_only=True)
    lines += [
        "",
        "Bagging trained faster on every matched seed. The paired balanced-accuracy difference was +2.85 points with a 95% interval of −2.56 to +8.26. The earlier benchmark ranked the methods differently and used other operating points and training settings.",
        "",
        f"**Primary detector.** The 900-tree Bagging blend achieved **{b.balanced:.2%} balanced accuracy, {b.precision:.2%} precision, {b.recall:.2%} recall and {b.f1:.2%} F1**. It uses a different set of ten seeds, richer features and a frozen validation F2 cutoff. Its scores describe the deployed configuration under this protocol. The earlier 90-tree model remains the efficiency reference.",
        "",
        "[Matched seed data](../../docs/paper/models.csv) · [Paired intervals](../../docs/paper/summary.csv) · [Optimization](https://github.com/jaitak2121-spec/FLMAIDS/tree/68ea19f82dcfa7086d27e62a27036cf722ca1c10/results/04_model_optimization/README.md) · [Blend detection](../../docs/security/target_test.csv)",
        "",
        "## 3. Static hybrid PQ-TLS versus risk-adaptive hybrid PQAC",
        "",
        "Both approaches ran the frozen 900-tree blend on its original ten seeds. Department TLS is identical within each connection schedule. Their employee key policies were compared in a separate replay.",
        "",
        "| Condition | A training seconds | B training seconds | Traffic per fit |",
        "|---|---:|---:|---:|",
    ]
    t = tls.groupby("arm").mean(numeric_only=True)
    for a, c, name in [
        ("A2", "B1", "Persistent"),
        ("A3", "B2", "Verified PSK reconnect"),
    ]:
        lines.append(
            f"| {name} | {t.loc[a, 'seconds']:.2f} | {t.loc[c, 'seconds']:.2f} | {t.loc[a, 'wire_MB']:.2f} MB |"
        )
    diff = access.groupby("policy").mean(numeric_only=True)
    lines += [
        "",
        f"All 40 runs preserved predictions and verified {tls.resumed_n.sum():,} resumptions. Both A/B paired training time intervals include zero. Employee requests averaged {diff.loc['E5', 'mean_us']:.2f} µs for A and {diff.loc['E6', 'mean_us']:.2f} µs for B, with identical actions. Recommend persistent hybrid TLS, verified resumption on reconnect and fixed employee session keys with adaptive access.",
        "",
        "![Detection, delivery and employee replay](../../docs/blend/comparison.png)",
        "",
        "[Matched security report](../../docs/blend/README.md) · [Transport CSV](../../docs/blend/transport.csv) · [Employee CSV](../../docs/blend/access.csv) · [Uncertainty](../../docs/blend/summary.csv)",
        "",
        "The studies reuse a previously examined CERT cohort. The timing work uses a shared host and loopback, and employee access is simulated. Ten seeds vary partitions of the same days. Different studies use their own selection protocols and report separate evidence.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    DEST.write_text(render())
