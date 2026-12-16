"""Six-model figures from local, frozen user-day runs. No fitting or selection."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import auc, precision_recall_curve, roc_curve

from src.unified.assigned import mean_curve
from src.unified.audit import ROOT, read

OUT = Path("docs/daily/primary")
METHODS = ["XGBoost", "MLP", "FedAvg", "FedProx", "FedXgbCyclic", "FedXgbBagging"]
MODES = {"iid": "IID", "department": "Department non-IID"}
COLORS = ["#1f77b4", "#774795", "#e3720c", "#ae3650", "#158147", "#087f9c"]
METRICS = {
    "accuracy": "Accuracy",
    "precision": "Precision",
    "recall": "Recall",
    "f1": "F1",
    "pr_auc": "PR-AUC",
    "roc_auc": "ROC-AUC",
    "fpr": "FPR",
    "seconds": "Train s",
    "bytes": "Payload B",
    "model_bytes": "File B",
}


def export(fig, name):
    for ext, meta in [
        ("png", {}),
        ("svg", {"Date": None}),
        ("pdf", {"CreationDate": None}),
    ]:
        path = OUT / f"{name}.{ext}"
        fig.savefig(path, dpi=300, metadata=meta)
        if ext == "svg":
            path.write_text(
                "\n".join(line.rstrip() for line in path.read_text().splitlines())
                + "\n"
            )
    plt.close(fig)


def collect():
    protocol = read(ROOT / "protocol.json")
    cfg = read(Path("configs/daily.json"))
    assert protocol == dict(cfg, frame_sha256=protocol["frame_sha256"])
    assert (
        cfg["seeds"] == [17, 29, 43]
        and cfg["clients"] == 5
        and cfg["tree_budget"] == 40
        and cfg["epochs"] == 10
    )
    rows, log, paths = [], [], {}
    for m in METHODS:
        for mode in ["pooled"] if m in METHODS[:2] else MODES:
            pr, roc = [], []
            for seed in cfg["seeds"]:
                folder = ROOT / str(seed) / mode / m
                r = read(folder / "metrics.json")
                assert (r["seed"], r["method"], r["mode"]) == (seed, m, mode)
                assert all(r[k] == v for k, v in read(folder / "locked.json").items())
                run = folder / str(r["rate"])
                config = read(run / "config.json")
                assert all(config[k] == v for k, v in cfg.items())
                hist = pd.read_csv(run / "history.csv")
                step = 5 if m == "FedXgbBagging" else 1
                np.testing.assert_array_equal(
                    hist.step,
                    np.arange(
                        step, (40 if "Xgb" in m or m == "XGBoost" else 10) + 1, step
                    ),
                )
                np.testing.assert_allclose(hist.val_ap.iloc[-1], r["val_ap"])
                for i, h in enumerate(hist.itertuples(), 1):
                    log.append(
                        {
                            "method": m,
                            "mode": mode,
                            "seed": seed,
                            "round": i if mode != "pooled" else 0,
                            "step": h.step,
                            "val_ap": h.val_ap,
                        }
                    )
                with np.load(folder / "predictions.npz") as z:
                    y, p, s = z["y"], z["p"], z["scenario"]
                if not rows:
                    reference = (y, s)
                np.testing.assert_array_equal(reference, (y, s))
                a, b, _ = precision_recall_curve(y, p)
                x, v, _ = roc_curve(y, p)
                np.testing.assert_allclose(
                    [auc(b, a), auc(x, v)], [r["pr_auc"], r["roc_auc"]]
                )
                for k in (1, 2, 3):
                    np.testing.assert_allclose(
                        (p[s == k] >= r["threshold"]).mean(), r[f"recall{k}"]
                    )
                pr.append((b[::-1], a[::-1]))
                roc.append((x, v))
                rows.append(r)
            paths[m, mode] = mean_curve(pr), mean_curve(roc)
    df = pd.DataFrame(rows)
    for m in METHODS[2:]:
        base = "XGBoost" if "Xgb" in m else "MLP"
        for metric in ["f1", "pr_auc"]:
            ref = df[df.method == base].set_index("seed")[metric]
            mask = df.method == m
            df.loc[mask, metric + "_retained_pct"] = (
                100 * df.loc[mask, metric] / df.loc[mask, "seed"].map(ref)
            )
    return df, pd.DataFrame(log), paths, protocol


def tables(df, logs, cfg):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "configuration.json").write_text(json.dumps(cfg, indent=2) + "\n")
    df.to_csv(OUT / "seeds.csv", index=False)
    grouped = logs.groupby(["method", "mode", "round", "step"]).val_ap
    logs = logs.assign(
        val_ap_mean=grouped.transform("mean"), val_ap_sd=grouped.transform("std")
    )
    logs.to_csv(OUT / "convergence.csv", index=False)
    fields = [
        *METRICS,
        "fp",
        "tp",
        "recall1",
        "recall2",
        "recall3",
        "val_ap",
        "rounds",
        "f1_retained_pct",
        "pr_auc_retained_pct",
    ]
    stats = df.groupby(["method", "mode"], sort=False)[fields].agg(["mean", "std"])
    stats.columns = ["_".join(c) for c in stats.columns]
    stats.to_csv(OUT / "results.csv")
    lines = [
        "| Method | Clients | " + " | ".join(METRICS.values()) + " |",
        "|---|---|" + "---:|" * len(METRICS),
    ]
    for (m, d), r in stats.iterrows():
        vals = []
        for key in METRICS:
            places = (
                0
                if "bytes" in key
                else 5
                if key == "fpr"
                else 4
                if key == "accuracy"
                else 3
            )
            vals.append(
                " ± ".join(f"{r[key + '_' + s]:.{places}f}" for s in ["mean", "std"])
            )
        lines.append("| " + " | ".join([m, MODES.get(d, "Pooled"), *vals]) + " |")
    (OUT / "results.md").write_text("\n".join(lines) + "\n")


def panel(df, logs, paths, mode):
    fig, ((pr, roc), (val, bar)) = plt.subplots(2, 2, figsize=(14, 10.2))
    fig.subplots_adjust(
        left=0.055, right=0.983, top=0.95, bottom=0.075, hspace=0.25, wspace=0.14
    )
    for i, m in enumerate(METHODS):
        key = "pooled" if i < 2 else mode
        rows = df[(df.method == m) & (df["mode"] == key)]
        style = {
            "color": COLORS[i],
            "lw": 1.8,
            "ls": ["--", ":", "-", "-.", "-", (0, (5, 1, 1, 1))][i],
        }
        for ax, path, metric in zip([pr, roc], paths[m, key], ["pr_auc", "roc_auc"]):
            ax.plot(
                *path,
                label=f"{m}  {rows[metric].mean():.3f} ± {rows[metric].std():.3f}",
                **style,
            )
        if i < 2:
            val.axhline(rows.val_ap.mean(), label=m + " final", **style)
        else:
            h = (
                logs[(logs.method == m) & (logs["mode"] == mode)]
                .groupby("round")
                .val_ap
            )
            label = m + {4: " · 1 tree/round", 5: " · 5 trees/round"}.get(
                i, " · 1 epoch/site"
            )
            val.plot(
                h.mean().index,
                h.mean(),
                marker=["o", "s", "o", "D"][i - 2],
                ms=3.4,
                label=label,
                **style,
            )
        for k in [1, 2, 3]:
            a = rows[f"recall{k}"]
            bar.bar(
                i + 0.25 * (k - 2),
                a.mean(),
                0.245,
                color=f"C{k - 1}",
                label=f"Scenario {k}" if not i else None,
                yerr=a.std(),
                error_kw={"lw": 1, "capsize": 2, "ecolor": "#29384b"},
            )
    pr.set(
        title="Test Precision-Recall Curve (Imbalanced Insider Detection)",
        xlabel="Recall (Malicious User-Days Caught)",
        ylabel="Precision",
    )
    roc.set(
        title="Test ROC Curve",
        xlabel="False Positive Rate (Benign Alarm Rate)",
        ylabel="True Positive Rate (Recall)",
        xlim=(0, 0.25),
        ylim=(-0.05, 1.05),
    )
    pr.legend(
        loc="upper right", fontsize=7.9, labelspacing=0.33, title="PR-AUC · mean ± SD"
    )
    roc.legend(loc="lower right", title="ROC-AUC · mean ± SD")
    val.set(
        title="Federated Convergence (Validation Average Precision)",
        ylabel="Validation AP",
        xlabel="Communication round  ·  work per round differs",
        ylim=(0, 0.68),
    )
    val.legend(loc="upper right", bbox_to_anchor=(1, 0.924), ncol=2, columnspacing=1)
    bar.set(
        title=f"Recall by CERT Insider Scenario ({MODES[mode]})",
        ylabel="Test Recall",
        ylim=(0, 1.22),
    )
    bar.set_xticks(
        range(6),
        ["XGBoost", "MLP", "FedAvg", "FedProx", "FedXgb\nCyclic", "FedXgb\nBagging"],
        fontsize=9,
    )
    bar.legend(ncol=3, loc="upper center")
    for ax in fig.axes:
        ax.grid(alpha=0.23)
        ax.set_axisbelow(True)
    export(fig, mode)


def compare(df, name, title, fields, models):
    fig, axs = plt.subplots(
        1,
        len(fields),
        figsize=(6.5 * len(fields), max(5.0, 2.1 + 0.74 * len(models))),
        squeeze=False,
    )
    fig.subplots_adjust(
        left=0.205 if len(fields) == 1 else 0.105,
        right=0.96,
        top=0.77,
        bottom=0.21 if len(models) < 6 else 0.15,
        wspace=0.37,
    )
    fig.suptitle(title, weight="bold", fontsize=14, y=0.97)
    for ax, (key, unit, scale) in zip(axs.flat, fields):
        for j, (mode, label, color, marker) in enumerate(
            [
                ("pooled", "Pooled", "#55586b", "D"),
                ("iid", "IID", "#1369a0", "o"),
                ("department", "Department non-IID", "#c35619", "s"),
            ]
        ):
            data = df[df["mode"] == mode]
            means, sd, ys = [], [], []
            for i, m in enumerate(models):
                a = data[data.method == m][key] * scale
                if len(a):
                    means.append(a.mean())
                    sd.append(a.std())
                    ys.append(i + [0, -0.15, 0.15][j])
            if ys:
                ax.errorbar(
                    means,
                    ys,
                    xerr=sd,
                    fmt=marker,
                    color=color,
                    capsize=3,
                    ms=6,
                    lw=1.6,
                    label=label,
                )
        ax.set_yticks(range(len(models)), models)
        ax.set_ylim(len(models) - 0.5, -0.5)
        ax.set_xlabel(unit)
        ax.grid(axis="x", alpha=0.25)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(left=min(0, ax.get_xlim()[0]))
        if "retained" in key:
            ax.axvline(100, color="gray", ls="--", lw=1)
    fig.legend(
        *axs[0, 0].get_legend_handles_labels(),
        loc="upper center",
        bbox_to_anchor=(0.5, 0.90),
        ncol=3,
        frameon=False,
        fontsize=9,
    )
    fig.text(
        0.5,
        0.018,
        "Mean ± sample SD across seeds 17, 29 and 43",
        ha="center",
        fontsize=9,
        color="#48586a",
    )
    export(fig, name)


def main():
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titleweight": "bold",
            "axes.titlesize": 12,
            "legend.fontsize": 8.5,
            "legend.title_fontsize": 9,
            "pdf.fonttype": 42,
            "svg.hashsalt": "flmaids-six",
            "path.simplify": False,
        }
    )
    df, logs, paths, cfg = collect()
    tables(df, logs, cfg)
    for mode in MODES:
        panel(df, logs, paths, mode)
    f = ("f1", "Test F1", 1)
    p = ("pr_auc", "Test PR-AUC", 1)
    b = ("bytes", "Bidirectional array payload (KiB)", 1 / 1024)
    for name, title, fields in [
        ("f1", "Detection at validation-selected thresholds", [f]),
        ("pr-auc", "Precision–recall ranking quality", [p]),
        (
            "precision-recall",
            "Precision and recall at the locked thresholds",
            [("precision", "Precision", 1), ("recall", "Recall", 1)],
        ),
        ("distribution", "Changing client assignment on the same test days", [f, p]),
        (
            "false-positives",
            "False alarms across 83,785 benign days",
            [("fp", "False positives", 1), ("fpr", "False positive rate (%)", 100)],
        ),
        ("communication", "Federated communication per selected fit", [b]),
        (
            "time",
            "Training time per selected fit",
            [("seconds", "Elapsed time (s)", 1)],
        ),
        (
            "size",
            "Serialized model size",
            [("model_bytes", "Checkpoint size (KiB)", 1 / 1024)],
        ),
        (
            "retention",
            "Performance relative to the same-seed centralized classifier",
            [
                ("f1_retained_pct", "F1 retained (%)", 1),
                ("pr_auc_retained_pct", "PR-AUC retained (%)", 1),
            ],
        ),
        ("boosting", "Cyclic versus bagged boosting at 40 trees", [f, p, b]),
    ]:
        compare(
            df,
            name,
            title,
            fields,
            METHODS[4:]
            if name == "boosting"
            else METHODS[2:]
            if name in ["retention", "communication", "distribution"]
            else METHODS,
        )


if __name__ == "__main__":
    main()
