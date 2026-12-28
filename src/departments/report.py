"""Build only the independent synthetic benchmark tables and plots."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter

OUT = Path("results/14_synthetic_clients")
METHODS = ["FedXgbBagging", "FedXgbCyclic"]
COLORS = ["#076b76", "#bc5022"]
METRICS = {
    "accuracy": "Accuracy",
    "balanced_accuracy": "Balanced accuracy",
    "precision": "Precision",
    "recall": "Recall",
    "f1": "F1",
    "fpr": "False positive rate",
    "average_precision": "Average precision",
    "train_s": "Training (s)",
    "upload_bytes": "Upload (MB)",
    "download_bytes": "Download (MB)",
    "payload_mb": "Total traffic (MB)",
    "model_bytes": "Final model (MB)",
}


def report():
    d, p, l = [
        pd.read_csv(OUT / f"{name}.csv")
        for name in ("runs", "profile", "by_department")
    ]
    assert len(d) == 20 and not d.duplicated(["method", "seed"]).any()
    a, b = [d[d.method == k].set_index("seed").sort_index() for k in METHODS]
    assert a.index.equals(b.index)
    stats = []
    lines = [
        "# Independent synthetic clients · Bagging versus Cyclic",
        "",
        "**Separate simulation.** These results use five newly generated departmental populations. The CERT detectors, L1 requests and L2 TLS workloads are excluded.",
        "",
        "[Five CSVs and generation protocol](../../synthetic/departments/README.md) · [Training code](../../src/departments/benchmark.py) · [Seed-level results](runs.csv) · [Summary](summary.csv) · [Transfers](transfers.csv)",
        "",
        "## Test results",
        "",
        "Each cell is the mean ± sample SD of ten runs on one fixed population. Percentages are displayed on a 0–100 scale. CSV rates are fractions and byte counts use decimal MB for display.",
        "",
        "| Measure | FedXgbBagging | FedXgbCyclic |",
        "|---|---:|---:|",
    ]
    for k, title in METRICS.items():
        pct = k not in ("train_s", "payload_mb") and not k.endswith("_bytes")
        scale = 100 if pct else 1e-6 if k.endswith("_bytes") else 1
        values = []
        for method, g in zip(METHODS, [a, b], strict=True):
            y = g[k] * scale
            values.append(f"{y.mean():.3f} ± {y.std():.3f}" + (" %" if pct else ""))
            stats.append([method, k, len(g), g[k].mean(), g[k].std()])
        lines.append("| " + " | ".join([title, *values]) + " |")
    pd.DataFrame(
        stats, columns=["method", "metric", "runs", "mean", "sample_sd"]
    ).to_csv(OUT / "summary.csv", index=False)
    totals = p.groupby("split")[["rows", "positive"]].sum()
    test = totals.loc["test"]
    lines += [
        "",
        f"Bagging had higher F1 in {(a.f1 > b.f1).sum()}/10 pairs and higher balanced accuracy in {(a.balanced_accuracy > b.balanced_accuracy).sum()}/10. It sent {1 - a.payload_mb.mean() / b.payload_mb.mean():.1%} less model data. Its mean recall was {a.recall.mean():.2%}. Always predicting benign scores {1 - test.positive / test.rows:.2%} accuracy, 50% balanced accuracy and zero F1. Neither model beats that trivial baseline on mean raw accuracy.",
        "",
        "![Paired detection and cost comparison](comparison.png)",
        "",
        "[Vector figure](comparison.pdf) · [Client profiles](profile.csv) · [Per-client outcomes](by_department.csv)",
        "",
        "## Department breakdown",
        "",
        "Values in the split columns are malicious / total active days. The last two columns show mean test F1 using the same global validation cutoff for all departments within each run.",
        "",
        "| Department | Train | Validation | Test | Bagging | Cyclic |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    names = p.department.unique()
    per = l.groupby(["department", "method"]).f1.mean().unstack().loc[names]
    for name in names:
        sizes = [
            f"{r.positive} / {r.rows:,}" for r in p[p.department == name].itertuples()
        ]
        lines.append(
            "| "
            + " | ".join([name, *sizes, *[f"{per.loc[name, m]:.2%}" for m in METHODS]])
            + " |"
        )
    lines += [
        "",
        "## Common protocol",
        "",
        "- Train on January–August 2025, calibrate on September–October and test on November–December. A simulated client uses only its own training matrix. The evaluation harness combines local validation scores and labels to maximize F1 separately per model and seed. Ties favor the lowest threshold. Apply it once to test scores. Compute global metrics from pooled test predictions before averaging across runs.",
        "- Each fit uses 120 histogram trees, depth 5, base probability 0.5, positive weight 5, L2 regularization 1, row and column subsampling 0.9 and one XGBoost thread per worker. The common nominal learning rate is 0.4. Bagging scales it by five simultaneous contributors to 0.08 per tree. Cyclic applies 0.4 per sequential step. No hyperparameter search or EWMA.",
        "- Each client adds 24 trees. Bagging trains five workers from one snapshot per round and appends deltas with Flower aggregate_bagging. Cyclic passes the updated ensemble through 120 sequential steps in repeated shuffled order. Seeds 17, 29, 43, 59, 71, 83, 97, 107, 127 and 149 set the paired client order and local sampling. Execution order alternates.",
        "- Training wall time includes matrix creation, local updates, serialization, format conversion and aggregation. It excludes feature generation, scoring and network delays. Both directions use measured UBJ payload lengths. Bagging uploads one tree while Cyclic returns the full updated model. Both receive the current model when participating. Count each recipient separately and omit final deployment, validation traffic, TLS and headers. This is an in-process simulation with logical client isolation.",
        "- Each department has different rates, schedules and incident mixtures. The same employees can recur across time. Ten model seeds quantify training variation only. No claim of generalization to real organizations or comparison with CERT follows from these scores.",
        "",
    ]
    (OUT / "README.md").write_text("\n".join(lines))
    fig, axs = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    fig.suptitle(
        "Independent synthetic departments   /   120 trees per model", fontsize=16
    )
    for ax, k, title in [
        (axs[0, 0], "f1", "A   Test F1 by paired seed"),
        (axs[0, 1], "train_s", "B   Training time (seconds)"),
    ]:
        ax.plot([0, 1], np.array([a[k], b[k]]), color="#b0bdca", lw=1.3, zorder=1)
        for i, g in enumerate([a, b]):
            ax.scatter([i] * 10, g[k], c=COLORS[i], s=23, zorder=2)
        ax.set_xticks([0, 1], METHODS)
        ax.set_xlim(-0.3, 1.3)
        ax.set_ylim(bottom=0)
        ax.set_title(title, loc="left", weight="bold")
    axs[0, 0].yaxis.set_major_formatter(PercentFormatter(1))
    ax = axs[1, 0]
    for i, m in enumerate(METHODS):
        ax.barh(
            np.arange(5) + (0.18 if i == 0 else -0.18),
            per[m],
            0.35,
            color=COLORS[i],
            label=m,
        )
    ax.set_yticks(np.arange(5), names)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.set_title("C   Mean test F1 by department", loc="left", weight="bold")
    ax = axs[1, 1]
    for i, g in enumerate([a, b]):
        ax.bar(
            np.arange(2) + 0.36 * (i - 0.5),
            g[["upload_bytes", "download_bytes"]].mean() / 1e6,
            0.35,
            color=COLORS[i],
            label=METHODS[i],
        )
    ax.set_xticks([0, 1], ["Upload", "Download"])
    ax.set_title("D   Mean model traffic (MB)", loc="left", weight="bold")
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2)
    for ax in axs.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="x" if ax == axs[1, 0] else "y", alpha=0.16)
    fig.savefig(OUT / "comparison.png", dpi=300)
    fig.savefig(OUT / "comparison.pdf", metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    report()
