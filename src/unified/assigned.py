"""Reproduce the three-method figure using only frozen benchmark artifacts."""
from src.unified.audit import PUBLIC, ROOT, read, replay, threshold

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import auc, average_precision_score, precision_recall_curve, roc_curve

OUT = PUBLIC / "assigned" / "assigned_methods_comparison"
LABELS = {
    "XGBoost": "XGBoost (centralized)",
    "FedAvg": "FL-MLP (FedAvg)",
    "FedXgbCyclic": "FL-XGBoost (FedXgbCyclic)",
}


def mean_curve(lines):
    """Average piecewise linear paths, retaining both ends of vertical segments."""
    grid = np.unique(np.concatenate([x for x, _ in lines]))
    edges = []
    for x, y in lines:
        right = np.interp(grid, x, y)
        left = np.interp(-grid, -x[::-1], y[::-1])
        edges.append(np.column_stack([left, right]))
    xx = np.repeat(grid, 2)
    yy = np.mean(edges, axis=0).ravel()
    np.testing.assert_allclose(auc(xx, yy), np.mean([auc(x, y) for x, y in lines]))
    return xx, yy


def load(method):
    mode = "pooled" if method == "XGBoost" else "department"
    runs = pd.read_csv(PUBLIC / "runs.csv", converters={"threshold": float})
    runs = runs[(runs.method == method) & (runs["mode"] == mode)]
    assert list(runs.seed) == [17, 29, 43]
    pr, roc, logs = [], [], []
    for row in runs.itertuples():
        folder = ROOT / str(row.seed) / mode / method
        locked = read(folder / "locked.json")
        assert (locked["threshold"], locked["rate"]) == (row.threshold, row.rate)
        run = folder / str(row.rate)
        base = ROOT / "partitions" / f"{row.seed}-department"
        ref = {}
        for part in ["val", "test"]:
            with np.load(base / f"{part}.npz") as data:
                ref.update({(part, key): data[key] for key in data.files})
        v, test = replay(run, method, ref, True)
        vy = ref["val", "y"]
        np.testing.assert_allclose(threshold(vy, v), row.threshold)
        h = pd.read_csv(run / "history.csv")
        np.testing.assert_array_equal(h.step, np.arange(1, (row.rounds or 40) + 1))
        np.testing.assert_allclose([average_precision_score(vy, v), h.val_ap.iloc[-1]], row.val_ap)
        logs.append(h.val_ap.to_numpy())
        with np.load(folder / "predictions.npz") as data:
            y, p, s = data["y"], data["p"], data["scenario"]
        np.testing.assert_allclose(test, p, atol=1e-7)
        np.testing.assert_array_equal(y, ref["test", "y"])
        np.testing.assert_array_equal(s, ref["test", "scenario"])
        for k in (1, 2, 3):
            hit = (p[s == k] >= row.threshold).mean()
            np.testing.assert_allclose(hit, getattr(row, f"recall{k}"))
        prec, rec, _ = precision_recall_curve(y, p)
        fpr, tpr, _ = roc_curve(y, p)
        np.testing.assert_allclose([auc(rec, prec), auc(fpr, tpr)], [row.pr_auc, row.roc_auc])
        pr.append((rec[::-1], prec[::-1]))
        roc.append((fpr, tpr))
    return runs, mean_curve(pr), mean_curve(roc), np.mean(logs, axis=0)


def main():
    torch.set_num_threads(1)
    OUT.parent.mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 10.5, "axes.titleweight": "bold", "legend.fontsize": 8,
                         "pdf.fonttype": 42, "svg.hashsalt": "flmaids", "axes.titlepad": 6})
    fig, ((pr, roc), (val, bars)) = plt.subplots(2, 2, figsize=(12, 8.8))
    fig.subplots_adjust(left=.05, right=.98, bottom=.061, top=.963, hspace=.20, wspace=.107)
    tables, histories = {}, {}
    for i, (method, label) in enumerate(LABELS.items()):
        rows, pc, rc, history = load(method)
        tables[method], histories[method] = rows, history
        style = dict(color=f"C{i}", ls="-" if i else "--", lw=1.9)
        pr.plot(*pc, **style, label=f"{label} (PR-AUC={rows.pr_auc.mean():.3f})")
        roc.plot(*rc, **style, label=f"{label} (ROC-AUC={rows.roc_auc.mean():.3f})")
    pr.set(title="Test Precision-Recall Curve (Imbalanced Insider Detection)",
           xlabel="Recall (Malicious User-Days Caught)", ylabel="Precision")
    pr.legend(loc="upper right")
    roc.set(title="Test ROC Curve", xlabel="False Positive Rate (Benign Alarm Rate)",
            ylabel="True Positive Rate (Recall)", xlim=(0, .25), ylim=(-.05, 1.05))
    roc.legend(loc="lower right")
    for method, color in [("FedXgbCyclic", "C0"), ("FedAvg", "C1")]:
        h = histories[method]
        unit = "boosting steps" if method == "FedXgbCyclic" else "rounds"
        val.plot(np.arange(1, len(h)+1), h, "o-", ms=3, color=color,
                 label=f"{LABELS[method]} · {len(h)} {unit}")
    val.axhline(histories["XGBoost"][-1], ls="--", color="black", label="Centralized XGBoost")
    val.set(title="Federated Convergence (Validation PR-AUC vs Round/Step)",
            xlabel="Communication Round (FedAvg) / Boosting Step (FedXgbCyclic)",
            ylabel="Validation PR-AUC (AP)", ylim=(0, .67))
    val.legend(loc="lower right")
    order = ["XGBoost", "FedXgbCyclic", "FedAvg"]
    for k in (1, 2, 3):
        vals = [tables[m][f"recall{k}"].mean() for m in order]
        bars.bar(np.arange(3)+(k-2)*.25, vals, .25, label=f"Scenario {k}")
    bars.set(title="Recall by CERT Insider Scenario (Non-IID Department Skew)",
             ylabel="Test Recall", ylim=(0, 1.08))
    bars.set_xticks(range(3), ["XGBoost\n(Central)", "XGB\n(FedXgbCyclic)", "MLP\n(FedAvg)"], fontsize=8)
    bars.legend(loc="upper right")
    for ax in fig.axes:
        ax.grid(alpha=.25)
    for ext, meta in [(".png", {}), (".pdf", {"CreationDate": None}), (".svg", {"Date": None})]:
        fig.savefig(OUT.with_suffix(ext), dpi=300, metadata=meta)
    plt.close(fig)
    svg = OUT.with_suffix(".svg")
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines())+"\n")
    df = pd.concat(tables.values())
    cols = ["val_ap", "pr_auc", "roc_auc", "precision", "recall", "f1", "recall1", "recall2", "recall3"]
    summary = []
    for m, rows in tables.items():
        for seed, values in [("mean", rows[cols].mean()), ("sample_sd", rows[cols].std().where(rows[cols].nunique() > 1, 0))]:
            summary.append(dict(method=m, mode=rows["mode"].iloc[0], seed=seed, **values))
    pd.concat([df, pd.DataFrame(summary)])[["method", "mode", "seed", "rate", "threshold",
        "rounds", "n1", "n2", "n3", *cols]].to_csv(OUT.with_suffix(".csv"), index=False)


if __name__ == "__main__":
    main()
