"""Replay saved checkpoints locally. Only aggregate confusion counts and metrics are exported."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve

from src.security.target import (
    CONFIGS,
    FRAME,
    PLUS,
    SEEDS,
    matrix,
    metadata,
    metrics,
    pick,
    scores,
    threshold,
    trace,
    tree,
)


def main():
    f = pd.read_parquet(FRAME)
    assert f.date.is_monotonic_increasing and not f.duplicated(["user", "date"]).any()
    keep = f.date.ge("2010-11-01").to_numpy()
    full = matrix(f)
    extra = metadata(f, full)[keep]
    x = full[keep]
    days = f[keep]
    val = days.date.lt("2011-01-01").to_numpy()
    s = days.scenario.to_numpy()
    y = (s > 0).astype(int)
    assert (~val).sum() == 84029 and y[~val].sum() == 244
    lock = pd.read_csv(
        "docs/security/target_validation.csv", float_precision="round_trip"
    )
    lock = lock[lock.chosen].set_index("seed")
    original = pd.read_csv("docs/security/target_test.csv").set_index("seed")
    rows = []

    def evaluate(name, seed, p):
        raw = threshold(y[val], p[val])
        valid = trace(days.user[val], p[val], raw, 0.75)
        fp, tp, cuts = roc_curve(y[val], valid, drop_intermediate=False)
        i = np.argmax(np.where(fp <= 0.0005, tp, -1))
        risk = trace(days.user[~val], p[~val], raw, 0.75)
        rules = {"Validation FPR cap": cuts[i]}
        if name == "Blend":
            rules["Locked F2"] = pick(y[val], valid, 2)
            np.testing.assert_allclose(
                [raw, rules["Locked F2"]],
                lock.loc[seed, ["raw", "cut"]].to_numpy(float),
            )
        for rule, cut in rules.items():
            result = metrics(y[~val], risk, cut, s[~val])
            if rule == "Locked F2":
                for k, v in result.items():
                    np.testing.assert_allclose(v, original.loc[seed, k])
            rows.append(
                dict(
                    method=name,
                    seed=seed,
                    rule=rule,
                    raw=raw,
                    threshold=cut,
                    validation_fpr=(valid[y[val] == 0] >= cut).mean(),
                    **result,
                )
            )

    paths = sorted(Path("results/paper").glob("Central_*.ubj"))
    assert len(paths) == 10
    first = None
    for path in paths:
        model = tree(path.read_bytes())
        assert model.num_boosted_rounds() == 120
        p = model.inplace_predict(x[:, :48])
        if first is not None:
            np.testing.assert_array_equal(p, first)
        else:
            first = p
        evaluate("Pooled", int(path.stem.split("_")[1]), p)
    for seed in SEEDS:
        p = np.mean(
            [
                scores(k, seed, extra if k in PLUS else x)
                for k in ["base", *CONFIGS, *PLUS]
            ],
            axis=0,
        )
        evaluate("Blend", seed, p)
    table = pd.DataFrame(rows)
    print(
        table.groupby(["method", "rule"])[
            ["balanced", "accuracy", "precision", "recall", "f1", "fpr"]
        ]
        .mean()
        .to_string()
    )
    table.to_csv("docs/blend/balanced_audit.csv", index=False)


if __name__ == "__main__":
    main()
