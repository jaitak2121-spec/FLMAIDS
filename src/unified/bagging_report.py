"""Score only validation-locked parallel models and compare frozen references."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src.evaluation.metrics import score
from src.unified.bagging import (
    CONTEXT,
    GRID,
    OUT,
    ROOT,
    augment,
    context,
    partition,
    threshold,
    tree,
)

PUBLIC = Path("docs/daily/parallel")
METRICS = [
    "accuracy",
    "precision",
    "recall",
    "f1",
    "pr_auc",
    "roc_auc",
    "fp",
    "tp",
    "fpr",
    "bytes",
    "seconds",
    "model_bytes",
    "rounds",
    "recall1",
    "recall2",
    "recall3",
]


def evaluate():
    locked = json.loads((OUT / "locked.json").read_text())
    assert set(locked) == {"matched", "expanded", "history", "history40", "paired40"}
    hist = pd.read_csv(OUT / "history.csv")
    assert len(hist) == 1056
    print(
        "Rounds with simultaneous five-way overlap",
        (hist.overlap > 0).sum(),
        "of",
        len(hist),
    )
    extra = context(test=True)
    np.testing.assert_array_equal(extra[:246423], context())
    rows = []
    for label, items in locked.items():
        assert len(items) == 6
        for r in items:
            seed, mode, i, n = r["seed"], r["mode"], r["candidate"], r["trees"]
            base = partition(seed, mode)
            folder = OUT / mode / str(seed) / str(i)
            assert GRID[i] == (r["rate"], r["depth"], r["weight"])
            model = tree((folder / f"{n}.ubj").read_bytes())
            assert model.num_boosted_rounds() == n
            for part in ["val", "test"]:
                path = base / f"{part}.npz"
                with np.load(path) as d:
                    x, y, s = d["x"], d["y"], d["scenario"]
                    assert len(y) == (37241 if part == "val" else 84029)
                if i >= CONTEXT:
                    x = augment(path, x, extra)
                p = model.inplace_predict(x)
                if part == "val":
                    np.testing.assert_allclose(
                        threshold(y, p), r["threshold"], rtol=0, atol=1e-12
                    )
                    np.testing.assert_allclose(
                        average_precision_score(y, p), r["val_ap"]
                    )
            with np.load(
                ROOT / str(seed) / mode / "FedXgbBagging" / "predictions.npz"
            ) as old:
                np.testing.assert_array_equal(old["y"], y)
                np.testing.assert_array_equal(old["scenario"], s)
            np.savez(folder / f"predictions-{n}.npz", p=p, y=y, scenario=s)
            metrics = score(y, p, r["threshold"])
            for k in [1, 2, 3]:
                metrics[f"recall{k}"] = (p[s == k] >= r["threshold"]).mean()
            rows.append(dict(**r, method=label, rounds=n // 5, **metrics))
    PUBLIC.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(PUBLIC / "runs.csv", index=False)
    hist.dropna(subset=["threshold"]).to_csv(PUBLIC / "validation.csv", index=False)
    old = pd.read_csv(PUBLIC.parent / "runs.csv")
    combined = pd.concat([old[old["mode"] != "pooled"], df])
    table = combined.groupby(["mode", "method"])[METRICS].agg(["mean", "std"])
    table.columns = ["_".join(c) for c in table.columns]
    table.to_csv(PUBLIC / "comparison.csv")
    print(
        df[
            [
                "mode",
                "seed",
                "method",
                "candidate",
                "trees",
                "f1",
                "recall",
                "fp",
                "tp",
                "pr_auc",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )
    print(
        table.loc[
            (slice(None), list(locked)),
            [
                "accuracy_mean",
                "precision_mean",
                "recall_mean",
                "recall_std",
                "f1_mean",
                "f1_std",
                "pr_auc_mean",
                "fp_mean",
                "bytes_mean",
            ],
        ]
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    evaluate()
