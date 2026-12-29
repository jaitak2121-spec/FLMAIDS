"""Render only recorded observations. All detection units in the CSVs are fractions."""

import pandas as pd
from scipy.stats import t

from src.application.final_report import MEASURES, METHODS, datasets, table
from src.application.report import LABELS, MODES, OUT
from src.investigation.maids import compare
from src.investigation.plots import draw

SCORES = MEASURES[:8]
COSTS = ["train_s", "infer_ms", "payload_mb", "model_kb", "peak_rss_mb", "delta_rss_mb"]


def read(name):
    return pd.read_csv(OUT / (name + ".csv"))


def interval(values):
    n = len(values)
    assert n > 1 and values.notna().all()
    half = t.ppf(0.975, n - 1) * values.sem()
    return [n, values.mean(), values.std(), values.mean() - half, values.mean() + half]


def stats(data, sec, access, dept, fresh):
    rows = []
    diffs = []

    def record(study, d, keys, by="method"):
        for k, g in d.groupby(by):
            for field in keys:
                if g[field].notna().all():
                    rows.append([study, k, field, *interval(g[field])])

    def pair(study, a, b, keys, index):
        for key in keys:
            x = a.set_index(index)[key] - b.set_index(index)[key]
            assert x.index.is_unique
            diffs.append([study, key, *interval(x), int((x > 0).sum())])

    for study, d in data.items():
        record(study, d, SCORES + COSTS)
        pair(
            study + " Bagging minus Cyclic",
            *(d[d.method == m] for m in METHODS),
            SCORES + COSTS,
            "seed",
        )
    old = pd.read_csv("results/18_release/detection.csv")
    for site, g in dept.groupby("site"):
        record(site, g, SCORES + ["tn", "fp", "fn", "tp"])
    for m in METHODS:
        d = data["Clients"]
        pair(
            m + " minus release 18",
            d[d.method == m],
            old[old.method == m],
            SCORES,
            "seed",
        )
    avg = fresh.groupby(["version", "population", "method"], as_index=False)[
        SCORES
    ].mean()
    avg.to_csv(OUT / "population_means.csv", index=False)
    cur = avg[avg.version == "new"]
    record("Fresh populations", cur, SCORES)
    pair(
        "Fresh Bagging minus Cyclic",
        *(cur[cur.method == m] for m in METHODS),
        SCORES,
        "population",
    )
    for m in METHODS:
        pair(
            "Fresh " + m + " minus release 18",
            cur[cur.method == m],
            avg[(avg.version == "baseline") & (avg.method == m)],
            SCORES,
            "population",
        )
    for name, frame, key in [("TLS", sec, "mode"), ("Session", access, "workflow")]:
        record(name, frame, frame.select_dtypes("number").columns.drop("seed"), key)
    for a, b in [("psk", "fresh"), ("adaptive", "psk"), ("persistent", "recovery")]:
        pair(
            a + " minus " + b,
            sec[sec["mode"] == a],
            sec[sec["mode"] == b],
            ["fl_s", "total_s", "access_us", "wire_bytes", "overhead_bytes"],
            "seed",
        )
    fields = ["metric", "n", "mean", "sample_sd", "lower95", "upper95"]
    pd.DataFrame(rows, columns=["study", "method", *fields]).to_csv(
        OUT / "summary.csv", index=False
    )
    pd.DataFrame(diffs, columns=["contrast", *fields, "positive_pairs"]).to_csv(
        OUT / "paired.csv", index=False
    )
    g = (
        dept.groupby(["method", "site"])[SCORES + ["tn", "fp", "fn", "tp"]]
        .mean()
        .reset_index()
    )
    g.to_csv(OUT / "site_means.csv", index=False)
    return g, cur


def pm(s):
    return f"{s.mean():.2f} $\\pm$ {s.std():.2f}"


def render(data, sec, access, g, cur):
    rows = []
    cost = []
    flat = []
    for label, d in {**data, "Fresh": cur}.items():
        for method, m in d.groupby("method"):
            name = label + " " + method[6:]
            rows.append(
                [
                    name,
                    str(len(m)),
                    f"{100 * m.accuracy.mean():.3f}",
                    *[f"{100 * m[k].mean():.2f}" for k in SCORES[1:5]],
                    f"{100 * m.fpr.mean():.3f}",
                    f"{m.pr_auc.mean():.4f}",
                    f"{m.roc_auc.mean():.6f}",
                ]
            )
            flat.append(
                dict(
                    study=label,
                    method=method,
                    **m[SCORES + ([] if label == "Fresh" else COSTS)].mean().to_dict(),
                )
            )
            if label != "Fresh":
                cost.append(
                    [
                        name,
                        str(int(m.steps.iloc[0])),
                        pm(m.train_s),
                        pm(m.infer_ms),
                        pm(m.payload_mb),
                        f"{m.model_kb.mean():.1f}",
                        f"{m.peak_rss_mb.mean():.1f}",
                    ]
                )
    pd.DataFrame(flat).to_csv(OUT / "comparison.csv", index=False)
    models = table(
        "Day-level detection means. Rates in percent. Units are ten CERT assignments, five client seeds or three fresh populations averaged over five seeds.",
        [
            "Study",
            "Units",
            "Acc.",
            "BA",
            "Prec.",
            "Recall",
            "F1",
            "FPR",
            "PR-AUC",
            "ROC-AUC",
        ],
        rows,
    )
    models += table(
        "Offline costs. Fit, batch inference and training payload show means and sample SD. RSS is sampled process memory.",
        ["Study", "Steps", "Fit s", "Batch ms", "MB", "Model kB", "RSS MB"],
        cost,
    )
    records = []
    for r in g.itertuples():
        records.append(
            [
                r.site,
                r.method[6:],
                *[f"{getattr(r, k):.1f}" for k in ("tn", "fp", "fn", "tp")],
                *[
                    f"{100 * getattr(r, k):.2f}"
                    for k in ("balanced_accuracy", "precision", "recall", "f1")
                ],
            ]
        )
    site = table(
        "Independent employee-days by department. Counts are means over five fits. Percentages average per-run ratios.",
        [
            "Department",
            "Strategy",
            "TN",
            "FP",
            "FN",
            "TP",
            "BA",
            "Precision",
            "Recall",
            "F1",
        ],
        records,
    )
    transport = []
    for label, mode in zip(LABELS, MODES, strict=True):
        m = sec[sec["mode"] == mode].mean(numeric_only=True)
        transport.append(
            [
                label,
                str(int(m.full)),
                str(int(m.resumed)),
                f"{m.full_ms:.3f}",
                f"{m.resumed_ms:.3f}" if m.resumed else "--",
                f"{m.fl_s:.3f}",
                f"{m.wire_bytes / 1e6:.3f}",
                f"{m.overhead_bytes / 1e6:.3f}",
                f"{m.access_us:.2f}",
            ]
        )
    security = table(
        "Three matched loopback runs per mode. No early updates. Local time includes policy and authorized resource handling.",
        [
            "Mode",
            "Full",
            "PSK",
            "Full ms",
            "PSK ms",
            "FL s",
            "Wire MB",
            "Extra MB",
            r"Local $\mu$s",
        ],
        transport,
    )
    keys = [
        "restored",
        "pending",
        "benign_direct",
        "benign_carried",
        "malicious_carried",
        "malicious_released",
    ]
    security += table(
        "Simulated employee review. Events are active days. Restorations count sessions and pending counts accounts.",
        [
            "Review",
            "Restored",
            "Pending",
            "Direct benign",
            "Prior benign",
            "Prior malicious",
            "Released malicious",
        ],
        [
            [k] + [f"{v[field].mean():.1f}" for field in keys]
            for k, v in access.groupby("workflow")
        ],
    )
    for name, s in [
        ("models", models),
        ("sites", site),
        ("security", security),
        ("tables", models + site + security),
    ]:
        (OUT / (name + ".tex")).write_text(s)


def run():
    data = datasets()
    sec = read("security")
    access = read("recovery")
    assert (
        sec.verified.all()
        and len(sec) == 21
        and sec.groupby("seed")[["transcript", "decisions_digest", "payload_bytes"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    g, cur = stats(data, sec, access, read("departments"), read("replication"))
    render(data, sec, access, g, cur)
    compare(data, sec)
    draw(data, sec, g)


if __name__ == "__main__":
    run()
