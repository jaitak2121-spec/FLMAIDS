"""Read frozen inputs. Recompute metrics without fitting or choosing test thresholds."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from src.evaluation.metrics import score
from src.unified import audit
from src.unified.daily import FEATURES
from src.unified.learning import CENTRAL, METHODS, TREES

OUT = Path("docs/daily/analysis")
PUBLIC = audit.PUBLIC
SEEDS = [17, 29, 43]
METRICS = [
    "accuracy",
    "precision",
    "recall",
    "f1",
    "pr_auc",
    "roc_auc",
    "fpr",
    "seconds",
    "bytes",
    "model_bytes",
    "recall1",
    "recall2",
    "recall3",
]
PAIRS = [("department", "FedXgbCyclic", "XGBoost"), ("iid", "FedTree", "FedXgbCyclic")]


def recheck():
    # Redirect the upstream audit's four CSV outputs to a scratch directory.
    with TemporaryDirectory() as temp, patch.object(audit, "PUBLIC", Path(temp)):
        audit.collect()
        for name in ("runs", "summary", "validation", "clients"):
            published = pd.read_csv(PUBLIC / f"{name}.csv")
            pd.testing.assert_frame_equal(
                published, pd.read_csv(Path(temp) / f"{name}.csv"), check_exact=True
            )
    print("All four published tables match the checkpoint audit", flush=True)


def fixed_mix_f1(recall, fpr, prevalence):
    return (
        2 * prevalence * recall / (prevalence * (1 + recall) + (1 - prevalence) * fpr)
    )


def full_table(df):
    records = []
    for mode in ["iid", "department"]:
        for method in METHODS:
            subset = df[(df.method == method) & df["mode"].isin(["pooled", mode])]
            assert sorted(subset.seed) == SEEDS
            record = {
                "comparison": mode,
                "method": method,
                "training": subset["mode"].iloc[0],
                "seeds": len(subset),
            }
            for field in METRICS:
                record[field + "_mean"] = subset[field].mean()
                record[field + "_sd"] = subset[field].std(ddof=1)
            records.append(record)
    return pd.DataFrame(records)


def diagnostic_rows(df):
    output = []
    for r in df.itertuples():
        if r.method not in TREES:
            continue
        folder = audit.ROOT / str(r.seed) / r.mode / r.method
        run = folder / str(r.rate)
        # Use original JSON precision for the threshold comparison.
        cut = json.loads((folder / "locked.json").read_text())["threshold"]
        mode = "iid" if r.method in CENTRAL else r.mode
        with np.load(audit.ROOT / "partitions" / f"{r.seed}-{mode}" / "val.npz") as v:
            pval, _ = audit.replay(run, r.method, {("val", "x"): v["x"]}, False)
            valid = score(v["y"], pval, cut)
        with np.load(folder / "predictions.npz") as d:
            y, p = d["y"], d["p"]
            fixed = score(y, p, 0.5)
            np.testing.assert_allclose(f1_score(y, p >= cut), r.f1)
        output.append(
            {
                "method": r.method,
                "mode": r.mode,
                "seed": r.seed,
                "rate": r.rate,
                "locked_cutoff": cut,
                "val_f1": valid["f1"],
                "val_precision": valid["precision"],
                "val_recall": valid["recall"],
                "val_pr_auc": valid["pr_auc"],
                "test_f1": r.f1,
                "test_pr_auc": r.pr_auc,
                "test_tp": r.tp,
                "test_fp": r.fp,
                "historical_cutoff_f1": fixed["f1"],
                "historical_cutoff_tp": fixed["tp"],
                "historical_cutoff_fp": fixed["fp"],
                "standardized_f1_7pct": fixed_mix_f1(r.recall, r.fpr, 0.07),
            }
        )
    return pd.DataFrame(output)


def pairs(df):
    rows = []
    for mode, a, b in PAIRS:
        for seed in SEEDS:
            sample = df[
                (df.seed == seed) & df["mode"].isin([mode, "pooled"])
            ].set_index("method")
            left, right = sample.loc[a], sample.loc[b]
            changes = {
                k: left[k] - right[k]
                for k in [
                    "f1",
                    "precision",
                    "recall",
                    "pr_auc",
                    "roc_auc",
                    "tp",
                    "fp",
                    "fn",
                    "recall1",
                    "recall2",
                    "recall3",
                ]
            }
            rows.append(dict(mode=mode, seed=seed, left=a, right=b, **changes))
    return pd.DataFrame(rows)


def history_check():
    frame = pd.read_parquet(audit.FRAME)
    # The same raw count definitions should sum to the historical per-user features.
    old = pd.DataFrame.from_dict(
        json.loads(Path("data/processed/features.json").read_text()), orient="index"
    ).fillna(0)
    np.testing.assert_array_equal(
        frame.groupby("user")[FEATURES].sum().sort_index(), old[FEATURES].sort_index()
    )
    dates = frame.date
    masks = [
        dates < "2010-11-01",
        (dates >= "2010-11-01") & (dates < "2011-01-01"),
        dates >= "2011-01-01",
    ]
    positive = frame.scenario > 0
    owners = set(frame.loc[positive, "user"])
    print(
        "Attributed accounts, active days, positive days:",
        len(owners),
        frame.user.isin(owners).sum(),
        positive.sum(),
    )
    for mask in masks:
        f = frame.loc[mask]
        print(
            len(f),
            f.date.min(),
            f.date.max(),
            f.user.nunique(),
            f.scenario.value_counts().to_dict(),
            f.loc[f.scenario > 0, "user"].nunique(),
        )
    print(
        "Previously positive test accounts",
        len(
            set(frame.loc[masks[2] & positive, "user"])
            & set(frame.loc[~masks[2] & positive, "user"])
        ),
    )
    print(
        "Scenario test account counts",
        frame[masks[2] & positive].groupby("scenario").user.nunique().to_dict(),
    )
    old_runs = pd.read_csv("results/main/all.csv")
    for r in old_runs.itertuples():
        with np.load(Path("results/main") / str(r.seed) / r.name / "scores.npz") as z:
            assert len(z["y"]) == 200 and z["y"].sum() == 14
            for k, v in score(z["y"], z["p"], 0.5).items():
                np.testing.assert_allclose(v, getattr(r, k))
    old_runs["fixed_daily_mix"] = fixed_mix_f1(
        old_runs.recall, old_runs.fpr, 244 / 84029
    )
    return old_runs.groupby("name")[
        ["f1", "precision", "recall", "fpr", "fixed_daily_mix", "pr_auc", "roc_auc"]
    ].mean()


def main():
    recheck()
    df = pd.read_csv(PUBLIC / "runs.csv")
    historical = history_check()
    diagnostics = diagnostic_rows(df)
    OUT.mkdir(parents=True, exist_ok=True)
    historical.to_csv(OUT / "historical.csv")
    diagnostics.to_csv(OUT / "operating-points.csv", index=False)
    full_table(df).to_csv(OUT / "all-methods.csv", index=False)
    pairs(df).to_csv(OUT / "differences.csv", index=False)


if __name__ == "__main__":
    main()
