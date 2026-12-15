"""Paired test-account resampling, conditional on frozen fits and dates."""

import json

import numpy as np
import pandas as pd

from src.unified.audit import FRAME, ROOT
from src.unified.diagnostics import OUT, PAIRS, SEEDS
from src.unified.learning import CENTRAL


def counts(groups, mode, method, seed):
    split = "pooled" if method in CENTRAL else mode
    folder = ROOT / str(seed) / split / method
    cutoff = json.loads((folder / "locked.json").read_text())["threshold"]
    with np.load(folder / "predictions.npz") as z:
        called = z["p"] >= cutoff
        actual = z["y"].astype(bool)
    # Per-account numerator and denominator, without averaging unequal day counts.
    return np.stack(
        [
            np.bincount(groups, weights=2 * (called & actual)),
            np.bincount(groups, weights=called.astype(int) + actual),
        ]
    )


def bootstrap(contributions, replicates=10000):
    # Shape = methods x seeds x two counts x accounts. Pair all fits on the same draws.
    n = contributions.shape[-1]
    rng = np.random.default_rng(20261215)
    draws = []
    for offset in range(0, replicates, 250):
        w = rng.multinomial(n, np.full(n, 1 / n), size=min(250, replicates - offset))
        totals = contributions @ w.T
        denominator = totals[:, :, 1]
        if (denominator == 0).any():
            raise ValueError("Undefined resampled F1")
        f = (totals[:, :, 0] / denominator).mean(axis=1)
        draws.extend(f[0] - f[1])
    return np.quantile(draws, [0.025, 0.975])


def main():
    with np.load(ROOT / "partitions/17-iid/test.npz") as z:
        groups = pd.factorize(
            pd.read_parquet(FRAME, columns=["user"]).iloc[z["idx"]].user, sort=True
        )[0]
    results = []
    for mode, a, b in PAIRS:
        contributions = np.array(
            [[counts(groups, mode, m, s) for s in SEEDS] for m in [a, b]]
        )
        total = contributions.sum(axis=-1)
        delta = np.subtract(*(total[:, :, 0] / total[:, :, 1]))
        published = pd.read_csv(OUT / "differences.csv")
        np.testing.assert_allclose(
            delta, published.loc[published["mode"] == mode, "f1"]
        )
        lo, hi = bootstrap(contributions)
        results.append(
            dict(
                mode=mode,
                left=a,
                right=b,
                mean=delta.mean(),
                seed_sd=delta.std(ddof=1),
                wins=int((delta > 0).sum()),
                account_p025=lo,
                account_p975=hi,
                **{
                    f"omit_{s}": np.delete(delta, i).mean() for i, s in enumerate(SEEDS)
                },
            )
        )
    pd.DataFrame(results).to_csv(OUT / "robustness.csv", index=False)


if __name__ == "__main__":
    main()
