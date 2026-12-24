"""Optional validation-only prefix study. Do not touch the test window."""

import numpy as np
import pandas as pd

from src.security.policy import trace
from src.team.final import PUBLIC
from src.team.models import (
    BAG,
    FRAME,
    C,
    config,
    metrics,
    sites,
    threshold,
    train,
    tree,
)
from src.validation.bench import FEATURES, context_features


def run():
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp(C["test"]))])
    tr = f.date.lt(C["validation"]).to_numpy()
    y = f.scenario.gt(0).to_numpy(dtype="int32")
    raw = np.log1p(f[FEATURES].to_numpy(float))
    x = np.column_stack(
        [(raw - raw[tr].mean(0)) / raw[tr].std(0), context_features(f)]
    ).astype("f")
    rows = []
    for seed in C["seeds"]:
        shards = [(x[i], y[i]) for i in sites(f, tr, seed)]
        data, history, _ = train(
            BAG, shards, (x[~tr], y[~tr]), seed, dict(config(BAG, y[tr]), trees=600)
        )
        model = tree(data)
        for step in history:
            n = step["trees"]
            if n not in (120, 210, 300, 450, 600):
                continue
            p = model.inplace_predict(x[~tr], iteration_range=(0, n))
            cutoff = threshold(y[~tr], p)
            score = trace(f.user[~tr], p, cutoff, 0.75)
            m = metrics(
                y[~tr], score, threshold(y[~tr], score), f.scenario.to_numpy()[~tr]
            )
            rows.append(dict(seed=seed, trees=n, fit_s=step["seconds"], **m))
        print("Validation only", seed, flush=True)
    pd.DataFrame(rows).to_csv(PUBLIC / "validation_sweep.csv", index=False)


if __name__ == "__main__":
    run()
