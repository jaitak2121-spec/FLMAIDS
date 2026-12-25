"""Replay fixed checkpoints. Timing refits use the same harness and data order."""

import json
import random
from time import perf_counter
from types import SimpleNamespace

import numpy as np
import pandas as pd

from src.paper.merge import merge_round
from src.paper.study import (
    BAG,
    CYC,
    FRAME,
    GRID,
    SEEDS,
    XGB,
    H,
    P,
    R,
    features,
    fit,
    metrics,
    quiet,
    trace,
    tree,
)
from src.team.models import load
from src.team.service import proxy, serve


def locked():
    lock = json.loads((P / "lock.json").read_text())
    assert lock["configuration"] == H and lock["selected"] == GRID[lock["idx"]]
    return lock


def jobs(lock):
    return {
        "Central": (XGB, 0),
        "Cyclic": (CYC, 0),
        "Bagging": (BAG, 0),
        "Selected": (BAG, lock["idx"]),
    }


def refit():
    lock = locked()
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp(H["test"]))])
    order = [(seed, name) for seed in SEEDS for name in jobs(lock)]
    random.Random(257).shuffle(order)
    for seed, name in order:
        method, i = jobs(lock)[name]
        fit(
            method,
            i,
            seed,
            f,
            tag=name,
            merge=merge_round if name == "Selected" else None,
        )
        assert (R / f"{method}-{i}-{seed}.ubj").read_bytes() == (
            R / f"{name}_{seed}.ubj"
        ).read_bytes()


def evaluate():
    lock = locked()
    f, _, _v, t, xs = load()
    data = features(xs)
    s = f.scenario.to_numpy()[t]
    y = (s > 0).astype(int)
    ids = f.user[t].tolist()
    rows = []
    for seed in SEEDS:
        order = list(jobs(lock))
        random.Random(seed).shuffle(order)
        for name in order:
            _method, i = jobs(lock)[name]
            file = R / f"{name}_{seed}"
            m = tree(file.with_suffix(".ubj").read_bytes())
            x = data[GRID[i]["features"]][t]
            np.testing.assert_array_equal(
                data[GRID[i]["features"]][~t],
                np.load(R / (GRID[i]["features"] + ".npy")),
            )
            raw, cut = (lock["thresholds"][name][str(seed)][k] for k in ["raw", "cut"])
            p = m.inplace_predict(x)
            times = []
            for _ in range(5):
                start = perf_counter()
                pred = m.inplace_predict(x)
                times.append(1000 * (perf_counter() - start))
                np.testing.assert_array_equal(pred, p)
            risk = trace(ids, p, raw, H["alpha"])
            meta = pd.read_csv(file.with_suffix(".csv")).iloc[0]
            for window, mask in [
                ("full", np.ones(len(y), dtype=bool)),
                ("february_on", f.date[t].ge(H["sensitivity"]).to_numpy()),
            ]:
                rows.append(
                    dict(
                        name=name,
                        seed=seed,
                        idx=i,
                        window=window,
                        infer_ms=np.median(times),
                        raw=raw,
                        cut=cut,
                        **{
                            k: meta[k]
                            for k in [
                                "seconds",
                                "rss_mb",
                                "delta_mb",
                                "payload",
                                "model_bytes",
                                "features",
                                "trees",
                                "rounds",
                                "pre_cpu",
                            ]
                        },
                        **metrics(y[mask], risk[mask], cut, s[mask]),
                    )
                )
            if name == "Selected":
                np.save(R / f"score_{seed}.npy", p)
    result = pd.DataFrame(rows)
    result.to_csv(P / "models.csv", index=False)
    print(
        result.query("window=='full'")
        .groupby("name")[["seconds", "balanced", "precision", "recall", "f1"]]
        .mean(),
        flush=True,
    )


def access():
    lock = locked()
    f, _, _, t, _ = load()
    states = proxy(f)[-t.sum() :]
    s = f.scenario.to_numpy()[t]
    y = (s > 0).astype(int)
    ids = f.user[t].tolist()
    days = f.date[t].map(lambda d: d.toordinal()).tolist()
    rows = []
    for seed in SEEDS:
        p = np.load(R / f"score_{seed}.npy")
        r = SimpleNamespace(
            seed=seed, alpha=H["alpha"], **lock["thresholds"]["Selected"][str(seed)]
        )
        risk = trace(ids, p, r.raw, r.alpha)
        order = ["static", "E5", "E6"]
        random.Random(seed).shuffle(order)
        for label in order:
            quiet()
            outcome = []
            a = serve(label, p, ids, days, states, r, y, s, decisions=outcome)
            if label != "static":
                np.testing.assert_array_equal(
                    np.array(outcome)[:, 0] == 4, risk >= r.cut
                )
            if label == "static":
                assert a["tier1"] == len(s)
            elif label == next(k for k in order if k != "static"):
                first = outcome
            else:
                assert first == outcome
            rows.append(
                {
                    k: a[k]
                    for k in [
                        "seed",
                        "policy",
                        "mean_us",
                        "median_us",
                        "p95_us",
                        "enforcement_us",
                        "tier1",
                        "tier2",
                        "tier3",
                        "tier4",
                        "benign_challenges",
                        "challenges",
                        "fp",
                        "tp",
                        "fn",
                    ]
                }
            )
        print("Replay", seed, flush=True)
    pd.DataFrame(rows).to_csv(P / "access.csv", index=False)


if __name__ == "__main__":
    refit()
    evaluate()
