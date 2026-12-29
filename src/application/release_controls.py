"""Offline comparators with the same feature choices, validation seeds and pair search."""

from itertools import combinations
from time import perf_counter

import numpy as np
import pandas as pd
import torch

from src.application.core import OUT, SEEDS, matrix, metrics, threshold, tree
from src.application.memory import Peak
from src.application.release import KINDS, OPTIONS
from src.departments.generate import DATA, PROFILES, TEST, split
from src.validation.bench import AVG, DEFAULT, MLP, PROX, XGB, infer, loadnet, train

METHODS = [XGB, MLP, AVG, PROX]
RATES = [0.01, 0.025, 0.05, 0.075, 0.1]


def windows(kind, testing):
    data = []
    for name in PROFILES:
        f = pd.read_csv(DATA / f"{name}.csv", parse_dates=["date"])
        if not testing:
            f = f.loc[f.date < TEST].copy()
        assert f.department.eq(name).all()
        x = matrix(f, kind)
        y = f.label.to_numpy("i")
        part = split(f.date)
        data.append({k: (x[part == k], y[part == k]) for k in np.unique(part)})
    return data


def prepare(data, name):
    def pool(parts):
        return tuple(np.concatenate(v) for v in zip(*parts, strict=True))

    shards = [d["train"] for d in data]
    if name != XGB:
        n = sum(len(x) for x, _ in shards)
        mean = sum(x.astype(float).sum(0) for x, _ in shards) / n
        sd = np.sqrt(
            np.maximum(
                sum((x.astype(float) ** 2).sum(0) for x, _ in shards) / n - mean**2,
                1e-8,
            )
        )

        def norm(pair):
            x, y = pair
            return ((x - mean) / sd).astype("f"), y

        shards = list(map(norm, shards))
    else:

        def norm(pair):
            return pair

    if name in (XGB, MLP):
        shards = [pool(shards)]
    return (
        shards,
        pool([norm(d["validation"]) for d in data]),
        [norm(d["test"]) for d in data if "test" in d],
    )


def fit(name, shards, val, seed, i):
    depth, weight, eta, _ = OPTIONS[i]
    conf = dict(
        DEFAULT,
        depth=depth,
        weight=weight,
        rate=eta,
        lr=RATES[i],
        sampling={"subsample": 0.9, "colsample_bytree": 0.9},
    )
    raw, _, info = train(name, shards, val, seed, conf)
    return raw, info


def predict(name, raw, x):
    return infer(tree(raw) if name == XGB else loadnet(raw, x.shape[1]), x)


def run():
    torch.set_num_threads(1)
    rows = []
    for kind in KINDS:
        data = windows(kind, False)
        for name in METHODS:
            shards, val, test = prepare(data, name)
            assert not test
            for seed in [211, 223]:
                pred = [
                    predict(name, fit(name, shards, val, seed, i)[0], val[0])
                    for i in range(5)
                ]
                for a, b in combinations(range(5), 2):
                    p = np.mean([pred[a], pred[b]], axis=0)
                    cut = threshold(val[1], p)
                    m = metrics(val[1], p, cut)
                    rows.append(
                        dict(
                            method=name,
                            kind=kind,
                            seed=seed,
                            a=a,
                            b=b,
                            cut=cut,
                            objective=(m["balanced_accuracy"] + m["f1"]) / 2,
                            **m,
                        )
                    )
                print(kind, name, seed, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "control_validation.csv", index=False, mode="x")
    means = df.groupby(["method", "kind", "a", "b"], as_index=False)[
        ["objective", "pr_auc"]
    ].mean()
    best = means.sort_values(
        ["objective", "pr_auc", "kind", "a", "b"],
        ascending=[False, False, True, True, True],
    ).drop_duplicates("method")
    best.to_csv(OUT / "control_lock.csv", index=False, mode="x")
    results = []
    for r in best.itertuples():
        name = r.method
        shards, val, test = prepare(windows(r.kind, True), name)
        for seed in SEEDS:
            monitor = Peak()
            models, info = zip(
                *(fit(name, shards, val, seed, i) for i in [r.a, r.b]), strict=True
            )

            def score(x, models=models, name=name):
                return np.mean([predict(name, m, x) for m in models], axis=0)

            cut = threshold(val[1], score(val[0]))
            start = perf_counter()
            p = np.concatenate([score(x) for x, y in test])
            ms = 1000 * (perf_counter() - start)
            results.append(
                dict(
                    method=name,
                    seed=seed,
                    kind=r.kind,
                    cut=cut,
                    infer_ms=ms,
                    **monitor.finish(),
                    train_s=sum(i["seconds"] for i in info),
                    payload_mb=sum(i["payload"] for i in info) / 1e6,
                    model_bytes=sum(map(len, models)),
                    **metrics(np.concatenate([y for x, y in test]), p, cut),
                )
            )
            print(name, seed, flush=True)
    pd.DataFrame(results).to_csv(OUT / "controls.csv", index=False, mode="x")


if __name__ == "__main__":
    run()
