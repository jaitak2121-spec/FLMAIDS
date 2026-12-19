"""Recompute validation cutoffs, replay held-out scores and verify shard assembly."""

import numpy as np
import pandas as pd

from src.unified.split import assign
from src.validation.bench import (
    FEATURES,
    FRAME,
    PUB,
    SEEDS,
    TREES,
    WORK,
    context_features,
    infer,
    loadnet,
    metrics,
    prepare,
    threshold,
    tree,
)
from src.validation.eligibility import inputs
from src.validation.stats import read


def main():
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    tr = f.date.lt("2010-11-01").to_numpy()
    a = np.log1p(f[FEATURES].values.astype(float))
    expected = np.column_stack(
        [(a - a[tr].mean(0)) / a[tr].std(0), context_features(f)]
    ).astype("f")
    for seed in SEEDS[:5]:
        for mode in ("department", "iid"):
            shards, (x, y), _, _ = prepare(f, mode, seed, 5)
            ids = f.user.map(assign(f.loc[tr], seed, mode, 5)).to_numpy()
            for i, (sx, sy) in enumerate(shards, 1):
                mask = tr & (ids == i)
                np.testing.assert_allclose(sx, expected[mask], atol=1e-6)
                np.testing.assert_array_equal(sy, f.scenario.to_numpy()[mask] > 0)
            np.testing.assert_allclose(x, expected[~tr], atol=1e-6)
    test, tx, _ = inputs()
    s = test.scenario.to_numpy()
    rows = []
    for arm in ("primary", "serial", "repeat", "offline", "cpu5", "scale"):
        for r in read(arm + "/runs").itertuples():
            folder = WORK / f"{arm}/{r.seed}-{r.mode}-{r.clients}"
            file = folder / r.method
            raw = file.with_suffix(".model").read_bytes()
            model = tree(raw) if r.method in TREES else loadnet(raw)
            if r.method in TREES:
                assert model.num_boosted_rounds() == r.updates
            assert len(raw) == r.model_bytes
            cutoff = threshold(y, infer(model, expected[~tr]))
            np.testing.assert_allclose(cutoff, r.threshold, atol=1e-8, rtol=0)
            p = infer(model, tx)
            np.testing.assert_array_equal(p, np.load(file.with_suffix(".npy")))
            for k, v in metrics(s > 0, p, r.threshold, s).items():
                np.testing.assert_allclose(v, getattr(r, k), atol=1e-10, rtol=0)
            if arm == "serial":
                np.testing.assert_array_equal(
                    p,
                    np.load(
                        WORK / "primary" / folder.name / file.with_suffix(".npy").name
                    ),
                )
            rows.append(
                {
                    "arm": arm,
                    "seed": r.seed,
                    "clients": r.clients,
                    "mode": r.mode,
                    "method": r.method,
                    "verified": True,
                }
            )
    pd.DataFrame(rows).to_csv(PUB / "replay.csv", index=False)


if __name__ == "__main__":
    main()
