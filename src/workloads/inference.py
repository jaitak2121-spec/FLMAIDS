"""Matched, single-thread warm scoring of both frozen detectors on real test days."""

import random
from time import perf_counter_ns

import numpy as np
import pandas as pd

from src.paper.blend import CACHE, check
from src.paper.evaluate import SEEDS as SMALL
from src.paper.evaluate import R, features, load, locked, metrics, trace, tree
from src.workloads.transport import DEST, GEN, SEEDS, checkpoints


def run():
    f, _, _, t, xs = load()
    s = f.scenario.to_numpy()[t]
    core = features(xs)["core"][t]
    x = [a[t] for a in xs]
    ref, lock = check()
    small = (
        pd.read_csv("docs/paper/models.csv")
        .query("window=='full' and name=='Selected'")
        .set_index("seed")
    )
    selected = locked()["thresholds"]["Selected"]
    jobs = [(900, i) for i in SEEDS] + [(90, i) for i in SMALL]
    random.Random(GEN).shuffle(jobs)
    results = []
    for size, seed in jobs:
        if size == 900:
            models = checkpoints(seed)
            data = [x[0], x[1], x[1], x[1], x[2], x[2]]
            expected = ref.loc[seed]
            raw, cut = lock.loc[seed, ["raw", "cut"]]
        else:
            models = [tree((R / f"Selected_{seed}.ubj").read_bytes())]
            data = [core]
            expected = small.loc[seed]
            raw, cut = [selected[str(seed)][k] for k in ("raw", "cut")]
        assert sum(m.num_boosted_rounds() for m in models) == size
        times = []
        for j in range(6):
            start = perf_counter_ns()
            parts = [m.inplace_predict(a) for m, a in zip(models, data, strict=True)]
            p = parts[0] if size == 90 else np.mean(parts, axis=0)
            times.append((perf_counter_ns() - start) / 1e6)
        if size == 900:
            np.testing.assert_array_equal(p, np.load(CACHE / f"{seed}.npy"))
        risk = trace(f.user[t], p, raw, 0.75)
        actual = metrics((s > 0).astype(int), risk, cut, s)
        for k, v in actual.items():
            np.testing.assert_allclose(v, expected[k], rtol=1e-10, atol=1e-12)
        results.append(
            {
                "trees": size,
                "seed": seed,
                "test_days": len(p),
                "median_ms": np.median(times[1:]),
                "ubj_bytes": sum(len(m.save_raw("ubj")) for m in models),
                **actual,
            }
        )
    pd.DataFrame(results).to_csv(DEST / "inference.csv", index=False)


if __name__ == "__main__":
    run()
