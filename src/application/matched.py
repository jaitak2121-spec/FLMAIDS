"""Equal-size sensitivity comparison within the same validation search."""

import json
from time import perf_counter

import pandas as pd

from src.application.core import (
    BAG,
    CYC,
    GRID,
    OUT,
    SEEDS,
    clients,
    metrics,
    score,
    threshold,
    train,
)


def select():
    v = pd.read_csv(OUT / "validation.csv")
    v = v[v.ids.map(lambda x: len(json.loads(x)) == 1)]
    g = (
        v.groupby(["method", "ids"])[["f1", "balanced_accuracy", "average_precision"]]
        .mean()
        .reset_index()
    )
    g["objective"] = (g.f1 + g.balanced_accuracy) / 2
    return {
        r.method: json.loads(r.ids)[0]
        for r in g.sort_values(
            ["objective", "average_precision", "ids"], ascending=[False, False, True]
        )
        .drop_duplicates("method")
        .itertuples()
    }


if __name__ == "__main__":
    lock = select()
    print(lock, flush=True)
    rows = []
    for seed in SEEDS:
        for method in (BAG, CYC):
            idx = lock[method]
            nodes = clients(GRID[idx][0], True)
            raw, cost = train(nodes, method, idx, seed)
            cut = threshold(*score(nodes, raw, "validation"))
            start = perf_counter()
            y, p = score(nodes, raw, "test")
            rows.append(
                dict(
                    method=method,
                    idx=idx,
                    seed=seed,
                    cut=cut,
                    infer_ms=1000 * (perf_counter() - start),
                    **cost,
                    **metrics(y, p, cut),
                )
            )
    pd.DataFrame(rows).to_csv(OUT / "matched.csv", index=False)
