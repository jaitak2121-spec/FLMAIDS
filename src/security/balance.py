"""Paired 1:1 sensitivity check on locked chronological models. Requires reviewed PR 1."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from flmaids.access_control import causal_risk_probs
from flmaids.metrics import best_balanced_threshold, best_threshold

from src.validation.bench import (
    BAG,
    CYC,
    FEATURES,
    FRAME,
    SEEDS,
    WORK,
    context_features,
    metrics,
    tree,
)


def main():
    frame = pd.read_parquet(FRAME)
    train = frame.date.lt("2010-11-01").to_numpy()
    test = frame.date.ge("2011-01-01").to_numpy()
    val = ~(train | test)
    a = np.log1p(frame[FEATURES].to_numpy(float))
    x = np.column_stack(
        [(a - a[train].mean(0)) / a[train].std(0), context_features(frame)]
    ).astype("f")
    s = frame.scenario.to_numpy()
    y = (s[test] > 0).astype(int)
    v = (s[val] > 0).astype(int)
    neg = np.flatnonzero(y == 0)
    assert (len(neg), y.sum()) == (83785, 244)
    rng = np.random.default_rng(42)
    draws = np.stack([rng.choice(neg, y.sum(), replace=False) for _ in range(1000)])

    def smooth(mask, p, t):
        # PR requires a label column for reporting. Supply a constant placeholder.
        df = (
            frame.loc[mask, ["user", "date"]]
            .rename(columns={"date": "day"})
            .reset_index(drop=True)
        )
        return causal_risk_probs(df.assign(label=0), p, thr=t, alpha=0.25)

    rows = []
    for seed in SEEDS:
        folder = (
            WORK
            / ("primary" if seed in SEEDS[:5] else "repeat")
            / f"{seed}-department-5"
        )
        for method in (BAG, CYC):
            model = tree((folder / f"{method}.model").read_bytes())
            pv = model.inplace_predict(x[val])
            pt = np.load(folder / f"{method}.npy")
            np.testing.assert_array_equal(pt, model.inplace_predict(x[test]))
            t = json.loads((folder / f"{method}.json").read_text())["threshold"]
            for score, va, te in [
                ("raw", pv, pt),
                ("PR1", smooth(val, pv, t), smooth(test, pt, t)),
            ]:
                for rule, cut in [
                    ("F1", t if score == "raw" else best_threshold(v, va)),
                    ("specificity97", best_balanced_threshold(v, va)),
                ]:
                    m = metrics(y, te, cut, s[test])
                    pred = te >= cut
                    acc = (pred[y == 1].mean() + (~pred[draws]).mean(axis=1)) / 2
                    weighted = np.average(
                        pred == y, weights=np.where(y, 1 / y.sum(), 1 / len(neg))
                    )
                    np.testing.assert_allclose(weighted, m["balanced"])
                    rows.append(
                        dict(
                            seed=seed,
                            method=method,
                            score=score,
                            rule=rule,
                            cut=cut,
                            **m,
                            weighted_50_50=weighted,
                            sampled_50_50=acc.mean(),
                            draw_sd=acc.std(ddof=1),
                        )
                    )
    out = pd.DataFrame(rows)
    out.to_csv(Path("docs/security/balance.csv"), index=False)
    print(
        out.groupby(["method", "score", "rule"])[
            [
                "accuracy",
                "balanced",
                "sampled_50_50",
                "recall",
                "precision",
                "f1",
                "fp",
                "tp",
            ]
        ]
        .mean()
        .to_string()
    )
    print(out.groupby(["method", "score", "rule"]).balanced.std())


if __name__ == "__main__":
    main()
