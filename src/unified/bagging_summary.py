"""Summarize fixed comparisons without selecting models from test results."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.unified.bagging import FRAME, OUT, ROOT
from src.unified.bagging_report import PUBLIC

NAMES = {
    "matched": "Tuned 16 / 40",
    "expanded": "Tuned 16 / 120",
    "history40": "History 48 / 40",
    "paired40": "History 48 / 40 paired",
    "history": "History 48 / 120",
}
MEASURES = [
    "accuracy",
    "precision",
    "recall",
    "f1",
    "pr_auc",
    "roc_auc",
    "fpr",
    "tp",
    "fp",
    "fn",
    "tn",
    "recall1",
    "recall2",
    "recall3",
    "bytes",
    "seconds",
]


def early():
    frame = pd.read_parquet(FRAME, columns=["user", "date", "scenario"])
    pos = frame[frame.scenario > 0]
    first = pos.drop_duplicates("user").index
    test = frame[frame.date >= "2011-01-01"].copy()
    test["first"] = test.index.isin(first)
    test["new"] = ~test.user.isin(pos[pos.date < "2011-01-01"].user)
    test = test.reset_index(drop=True)
    runs = pd.read_csv(PUBLIC / "runs.csv", converters={"threshold": float})
    rows = []
    old = pd.read_csv(PUBLIC.parent / "runs.csv", converters={"threshold": float})
    for r in pd.concat([runs, old[old.method == "FedXgbBagging"]]).itertuples():
        if r.method == "FedXgbBagging":
            p = ROOT / str(r.seed) / r.mode / r.method / "predictions.npz"
        else:
            p = (
                OUT
                / r.mode
                / str(r.seed)
                / str(int(r.candidate))
                / f"predictions-{int(r.trees)}.npz"
            )
        with np.load(p) as z:
            called = z["p"] >= r.threshold
            np.testing.assert_array_equal(z["y"], test.scenario > 0)
        for name, mask in {
            "first_positive_day": test["first"],
            "previously_positive": ~test.new,
            "no_prior_incident_before_test": test.new,
        }.items():
            ids = test.index[mask & (test.scenario > 0)]
            rows.append(
                {
                    "method": r.method,
                    "mode": r.mode,
                    "seed": r.seed,
                    "subset": name,
                    "days": len(ids),
                    "accounts": test.loc[ids, "user"].nunique(),
                    "caught": int(called[ids].sum()),
                    "recall": called[ids].mean(),
                }
            )
    pd.DataFrame(rows).to_csv(PUBLIC / "early.csv", index=False)
    print(pd.DataFrame(rows).query("method=='history'").to_string(index=False))


def summary():
    old = pd.read_csv(PUBLIC.parent / "runs.csv")
    new = pd.read_csv(PUBLIC / "runs.csv")
    new["method"] = new.method.map(NAMES)
    refs = pd.concat(
        [pd.read_csv(PUBLIC / "fedtree.csv"), pd.read_csv(PUBLIC / "references.csv")]
    )
    refs["method"] = (
        refs.method.replace({"FedTreeHistory": "FedTree"})
        + " 48 / "
        + refs.trees.astype(str)
    )
    data = pd.concat([old, new, refs])
    assert (data.tp + data.fn).eq(244).all() and (data.tn + data.fp).eq(83785).all()
    for key, expected in {
        "accuracy": (data.tp + data.tn) / 84029,
        "recall": data.tp / 244,
        "f1": 2 * data.tp / (2 * data.tp + data.fp + data.fn),
        "precision": data.tp / (data.tp + data.fp),
        "fpr": data.fp / 83785,
    }.items():
        np.testing.assert_allclose(data[key], expected)
    stats = data.groupby(["method", "mode"], sort=False)[MEASURES].agg(["mean", "std"])
    stats.columns = ["_".join(c) for c in stats.columns]
    stats.to_csv(PUBLIC / "all_metrics.csv")
    lines = [
        "| Method | Split | Accuracy % | Precision % | Recall % | F1 | PR-AUC | ROC-AUC | False alarms |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for (m, mode), r in stats.iterrows():
        vals = []
        for k in ["accuracy", "precision", "recall", "f1", "pr_auc", "roc_auc", "fp"]:
            scale = 100 if k in ["accuracy", "precision", "recall"] else 1
            decimals = 1 if k == "fp" else 2 if k in ["precision", "recall"] else 3
            if k == "roc_auc":
                decimals = 6
            vals.append(
                " ± ".join(
                    f"{scale * r[k + '_' + s]:.{decimals}f}" for s in ["mean", "std"]
                )
            )
        lines.append("| " + " | ".join([m, mode, *vals]) + " |")
    (PUBLIC / "table.md").write_text("\n".join(lines) + "\n")
    models = [
        "FedXgbBagging",
        "Tuned 16 / 40",
        "History 48 / 40",
        "History 48 / 120",
        "FedTree 48 / 120",
        "FedXgbCyclic 48 / 120",
        "XGBoost 48 / 120",
    ]
    names = [
        "Original bagging · 40",
        "Tuned bagging · 40",
        "History bagging · 40",
        "History bagging · 120",
        "History FedTree · 120",
        "History cyclic · 120",
        "History pooled · 120",
    ]
    fig, axes = plt.subplots(1, 3, figsize=(13, 5), sharey=True)
    fig.subplots_adjust(left=0.175, bottom=0.15, right=0.978, top=0.775, wspace=0.19)
    fig.text(
        0.035,
        0.92,
        "Detection with local account history",
        fontsize=17,
        weight="bold",
        color="#13334b",
    )
    fig.text(
        0.035,
        0.856,
        "CERT r4.2    /    84,029 test days    /    244 positives    /    Labels show tree counts",
        fontsize=10,
    )
    for j, (key, title) in enumerate(
        [
            ("recall", "Malicious days caught (%)"),
            ("f1", "F1 score"),
            ("fp", "False alarms (log scale)"),
        ]
    ):
        ax = axes[j]
        for mode, name, color, shift in [
            ("iid", "IID", "#156999", -0.135),
            ("department", "Department", "#b54810", 0.135),
            ("pooled", "Pooled", "#41485c", 0),
        ]:
            for i, m in enumerate(models):
                sub = data.loc[(data.method == m) & (data["mode"] == mode), key] * (
                    100 if key == "recall" else 1
                )
                if sub.empty:
                    continue
                ax.plot([sub.min(), sub.max()], [i + shift] * 2, lw=1.5, color=color)
                ax.scatter(sub, [i + shift] * 3, s=12, c=color)
                ax.scatter(
                    sub.mean(),
                    i + shift,
                    s=52,
                    c=color,
                    marker="D",
                    edgecolor="white",
                    linewidth=0.6,
                    label=name if i in (0, 6) else None,
                    zorder=4,
                )
        ax.set_yticks(range(len(names)), names)
        ax.set_ylim(6.55, -0.55)
        ax.set_title(title, fontsize=11, weight="bold", pad=10)
        if key == "fp":
            ax.set_xscale("log")
        else:
            ax.set_xlim(0, 100 if j == 0 else 1)
        ax.axhspan(2.55, 3.45, color="#edf5f5", zorder=-1)
        ax.grid(axis="x", alpha=0.23)
        ax.spines[["left", "right", "top"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="upper right",
        bbox_to_anchor=(0.98, 0.965),
        frameon=False,
        ncol=3,
    )
    fig.text(
        0.035,
        0.035,
        "Diamonds show means. Dots and lines show three seeds and their range. The horizontal FedTree control uses local positive replication.",
        fontsize=9,
    )
    fig.savefig(OUT / "preview.png", dpi=90)
    fig.savefig(PUBLIC / "comparison.png", dpi=300)
    fig.savefig(PUBLIC / "comparison.svg")
    plt.close(fig)


if __name__ == "__main__":
    early()
    summary()
