"""Frozen 900-tree CERT replay plus validation-selected smoothing sensitivity."""

import numpy as np
import pandas as pd

from src.edition.study import OUT, choose, metrics
from src.paper.blend import check
from src.security.policy import trace
from src.security.target import CONFIGS, PLUS, SEEDS, scores
from src.team.models import load, threshold


def run():
    ref, lock = check()
    f, _tr, v, t, x = load()
    y = f.scenario.gt(0).to_numpy("i")

    def predict(seed, mask):
        return np.mean(
            [
                scores(k, seed, x[2 if k in PLUS else 1][mask])
                for k in ["base", *CONFIGS, *PLUS]
            ],
            axis=0,
        )

    rows = []
    for seed in SEEDS:
        p = predict(seed, v)
        raw = threshold(y[v], p)
        assert raw == lock.loc[seed, "raw"]
        for alpha in [0.75, 0.5, 1]:
            r = trace(f.user[v], p, raw, alpha)
            for beta in [2, 1.5, 1]:
                c = choose(y[v], r, beta)
                if alpha == 0.75 and beta == 2:
                    assert c == lock.loc[seed, "cut"]
                rows.append(
                    dict(
                        seed=seed,
                        alpha=alpha,
                        beta=beta,
                        raw=raw,
                        cut=c,
                        **metrics(y[v], r, c),
                    )
                )
    d = pd.DataFrame(rows)
    d["objective"] = (d.balanced + d.f1) / 2
    d.to_csv(OUT / "cert_validation.csv", index=False, mode="x")
    alpha, beta = d.groupby(["alpha", "beta"], sort=False).objective.mean().idxmax()
    selected = pd.concat(
        [
            d[(d.alpha == a) & (d.beta == b)].assign(arm=arm)
            for arm, a, b in [("frozen", 0.75, 2), ("sensitivity", alpha, beta)]
        ]
    )
    selected.to_csv(OUT / "cert_locked.csv", index=False, mode="x")
    result = []
    for seed in SEEDS:
        p = predict(seed, t)
        np.testing.assert_array_equal(p, np.load(f"results/blend/{seed}.npy"))
        for row in selected[selected.seed == seed].itertuples():
            r = trace(f.user[t], p, row.raw, row.alpha)
            m = metrics(y[t], r, row.cut)
            if row.arm == "frozen":
                assert all(m[k] == ref.loc[seed, k] for k in ["tn", "fp", "fn", "tp"])
            result.append(
                dict(seed=seed, arm=row.arm, alpha=row.alpha, beta=row.beta, **m)
            )
    pd.DataFrame(result).to_csv(OUT / "cert_replay.csv", index=False, mode="x")


if __name__ == "__main__":
    run()
