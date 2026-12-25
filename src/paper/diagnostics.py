"""Post-lock sensitivity analysis on validation only. No model substitution."""

import random

import numpy as np
import pandas as pd

from src.paper.evaluate import locked
from src.paper.study import (
    CYC,
    FRAME,
    SEEDS,
    H,
    P,
    R,
    cuts,
    metrics,
    quiet,
    sites,
    train,
    tree,
)
from src.validation.bench import DEFAULT


def early():
    # Simulated online stopping at the first three non-improving checkpoints.
    history = pd.read_csv(P / "learning.csv")
    rows = []
    for (method, idx, seed), g in history.groupby(["method", "idx", "seed"]):
        if idx not in (0, locked()["idx"]):
            continue
        best = None
        stale = 0
        for r in g.sort_values("trees").itertuples():
            if best is None or r.val_ap > best.val_ap:
                best = r
                stale = 0
            else:
                stale += 1
            if stale == 3:
                break
        rows.append(
            {
                "method": method,
                "idx": idx,
                "seed": seed,
                "stop_trees": r.trees,
                "best_trees": best.trees,
                "stop_s": r.seconds,
                "best_ap": best.val_ap,
                "final_ap": g.iloc[-1].val_ap,
            }
        )
    pd.DataFrame(rows).to_csv(P / "early_stopping.csv", index=False)


def sensitivity():
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp(H["test"]))])
    tr = f.date.lt(H["validation"]).to_numpy()
    x = np.load(R / "core.npy", mmap_mode="r")
    s = f.scenario.to_numpy()
    y = (s > 0).astype("int32")
    rows = []
    distribution = []
    for seed in SEEDS:
        ids = sites(f, tr, seed)
        order = list(range(5))
        random.Random(seed).shuffle(order)
        for j, i in enumerate(ids):
            distribution.append(
                {
                    "seed": seed,
                    "client": j + 1,
                    "visit": order.index(j) + 1,
                    "days": len(i),
                    "positives": int(y[i].sum()),
                    "departments": f.department.iloc[i].nunique(),
                }
            )
        # Lower step size matches the original per-tree Bagging shrinkage.
        quiet()
        data, _, _ = train(
            CYC,
            [(x[i], y[i]) for i in ids],
            (x[~tr], y[~tr]),
            seed,
            dict(DEFAULT, rate=0.08),
        )
        p = tree(data).inplace_predict(x[~tr])
        _, risk, opts = cuts(y[~tr], p, f.user[~tr])
        rows.append(
            dict(seed=seed, rate=0.08, **metrics(y[~tr], risk, opts["F1"], s[~tr]))
        )
        print("Validation rate sensitivity", seed, flush=True)
    pd.DataFrame(rows).to_csv(P / "cyclic_sensitivity.csv", index=False)
    pd.DataFrame(distribution).to_csv(P / "clients.csv", index=False)


if __name__ == "__main__":
    early()
    sensitivity()
