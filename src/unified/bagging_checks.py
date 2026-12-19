"""Independent checks on causal features, shard assignments and paired changes."""

import json

import numpy as np
import pandas as pd

from src.unified.bagging import (
    FEATURES,
    FRAME,
    MODES,
    OUT,
    SEEDS,
    context,
    partition,
)
from src.unified.bagging_report import PUBLIC
from src.unified.uncertainty import bootstrap, counts


def main():
    f = pd.read_parquet(FRAME)
    extra = context(True)
    # Recompute each account independently using strictly lagged rows.
    for _, g in f.groupby("user"):
        a = np.log1p(g[FEATURES].astype(float))
        prev = a.shift(1)
        independent = np.column_stack(
            [
                a - prev.expanding().mean().fillna(0),
                prev.rolling(7, min_periods=1).mean().fillna(0),
            ]
        )
        np.testing.assert_allclose(extra[g.index], independent, rtol=1e-6, atol=1e-6)
    locked = json.loads((OUT / "locked.json").read_text())
    results = []
    for mode in MODES:
        for seed in SEEDS:
            base = partition(seed, mode)
            info = json.loads((base / "manifest.json").read_text())
            all_ids = []
            for node in range(1, 6):
                with (
                    np.load(base / f"{node}.npz") as orig,
                    np.load(OUT / "shards" / mode / str(seed) / f"{node}.npz") as aug,
                ):
                    ids = orig["idx"]
                    assert f.iloc[ids].user.map(info["users"]).eq(node).all()
                    np.testing.assert_array_equal(aug["x"][:, :16], orig["x"])
                    np.testing.assert_array_equal(aug["x"][:, 16:], extra[ids])
                    np.testing.assert_array_equal(aug["y"], orig["y"])
                    all_ids.extend(ids)
            np.testing.assert_array_equal(sorted(all_ids), np.arange(209182))
            with np.load(base / "test.npz") as z:
                np.testing.assert_array_equal(z["idx"], np.arange(246423, 330452))
                groups = pd.factorize(f.iloc[z["idx"]].user, sort=True)[0]
        old = [counts(groups, mode, "FedXgbBagging", s) for s in SEEDS]
        for label, items in locked.items():
            new = []
            for r in items:
                if r["mode"] != mode:
                    continue
                assert r["seed"] == SEEDS[len(new)]
                folder = OUT / mode / str(r["seed"]) / str(r["candidate"])
                with np.load(folder / f"predictions-{r['trees']}.npz") as z:
                    pos = z["p"] >= r["threshold"]
                    y = z["y"]
                    new.append(
                        [
                            np.bincount(groups, weights=2 * (pos & y)),
                            np.bincount(groups, weights=pos + y),
                        ]
                    )
            pair = np.array([new, old])
            total = pair.sum(axis=-1)
            delta = np.subtract(*(total[:, :, 0] / total[:, :, 1]))
            lo, hi = bootstrap(pair)
            results.append(
                {
                    "mode": mode,
                    "method": label,
                    "f1_delta": delta.mean(),
                    "wins": (delta > 0).sum(),
                    "p025": lo,
                    "p975": hi,
                }
            )
    pd.DataFrame(results).to_csv(PUBLIC / "paired.csv", index=False)
    print(pd.DataFrame(results))


if __name__ == "__main__":
    main()
