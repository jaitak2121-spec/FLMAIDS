"""Isolated offline FedXgbBagging study. No test inputs to candidate selection."""

import json
import os
import random
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import xgboost as xgb

from src.application.core import (
    SEEDS,
    aggregate,
    matrix,
    threshold,
    tree,
    update,
)
from src.departments.generate import DATA, FEATURES, PROFILES, TEST, VALID
from src.investigation.search import hashes

OUT = Path(os.environ.get("BULK_OUTPUT", "results/21_bulk"))
CACHE = OUT / ".cache"
PREV = Path("results/20_investigation")
FRESH = [20270131, 20270201, 20270202]
# input view, trees per component, depth pair, positive weights, rate, size adjustment
BASE = ("profile", 120, (3, 5), (2, 10), 0.08, False)
ARMS = {
    "Original": BASE,
    "Unweighted": (*BASE[:3], (1, 1), 0.08, False),
    "Local ratio": (*BASE[:3], None, 0.08, False),
    "Site scaling": (*BASE[:-1], True),
    "900 trees": ("profile", 450, *BASE[2:]),
    "900 slow": ("profile", 450, (3, 5), (2, 10), 0.025, False),
    "Peer": ("peer", *BASE[1:]),
    "Combined": ("combined", *BASE[1:]),
    "Compact": ("compact", *BASE[1:]),
    "Compact shallow": ("compact", 120, (2, 3), (1, 5), 0.10, False),
    "Compact weighted": ("compact", 120, (3, 4), (5, 15), 0.06, False),
    "Compact scaled": ("compact", 120, (3, 5), (2, 10), 0.08, True),
}


def check():
    if hashes() != json.loads((PREV / "lock.json").read_text())["hashes"]:
        raise ValueError("Original data changed")


def xview(f, kind):
    safe = f[["date", "user", *FEATURES]]
    if kind == "profile":
        return matrix(safe, "profile")
    from src.bulk.features import build

    peer, signals = build(safe)
    if kind == "compact":
        return signals.to_numpy(dtype="f")
    if kind not in ("peer", "combined"):
        raise ValueError(kind)
    return np.column_stack(
        [matrix(safe, "profile"), peer if kind == "peer" else signals]
    ).astype("f")


def onset(f):
    return f.label.eq(1) & f.groupby("user").label.shift(fill_value=0).eq(0)


def prepare(kind):
    nodes = []
    targets = []
    first = []
    for name in PROFILES:
        f = pd.read_csv(DATA / f"{name}.csv", parse_dates=["date"])
        f = f[f.date < TEST].copy()
        assert f.department.eq(name).all() and f.user.str.startswith(name + "-").all()
        train = (f.date < VALID).to_numpy()
        x = xview(f, kind)
        y = f.label.to_numpy("i")
        nodes.append((xgb.DMatrix(x[train], label=y[train], nthread=1), x[~train]))
        targets.extend(y[~train])
        first.extend(onset(f)[~train])
    return nodes, np.array(targets), np.array(first)


def component(nodes, seed, arm, k):
    _, trees, depth, weights, rate, scale = ARMS[arm]
    order = list(range(5))
    random.Random(seed).shuffle(order)
    sizes = np.sqrt([a.num_row() for a, b in nodes])
    factors = sizes / sizes.mean() if scale else np.ones(5)
    params = []
    for i, (dm, _) in enumerate(nodes):
        n = dm.get_label().sum()
        w = weights[k] if weights else float(np.sqrt((dm.num_row() - n) / n))
        params.append(
            {
                "objective": "binary:logistic",
                "base_score": 0.5,
                "tree_method": "hist",
                "nthread": 1,
                "max_depth": depth[k],
                "eta": float(rate * 5 * factors[i] / 5),
                "scale_pos_weight": w,
                "reg_lambda": 1,
                "subsample": 0.9,
                "colsample_bytree": 0.9,
            }
        )
    raw = b""
    up = down = 0
    start = perf_counter()
    with ThreadPoolExecutor(5) as pool:
        for step in range(trees // 5):
            jobs = [
                pool.submit(
                    update,
                    nodes[i][0],
                    raw,
                    dict(params[i], seed=seed * 1000 + 100 * j + step),
                    True,
                )
                for j, i in enumerate(order)
            ]
            parts = [j.result() for j in jobs]
            up += sum(map(len, parts))
            down += len(raw) * 5
            raw = aggregate(raw, parts, True, 1)
    elapsed = perf_counter() - start
    assert tree(raw).num_boosted_rounds() == trees
    return raw, elapsed, up, down


def predict(models, arrays):
    return np.mean(
        [
            np.concatenate([m.inplace_predict(x) for x in arrays])
            for m in map(tree, models)
        ],
        axis=0,
    )


def train_group(kind):
    check()
    CACHE.mkdir(parents=True, exist_ok=True)
    if (OUT / "lock.json").exists():
        raise FileExistsError("Locked")
    nodes, y, first = prepare(kind)
    old = (
        pd.read_csv(PREV / "detection.csv")
        .query("method=='FedXgbBagging'")
        .set_index("seed")
    )
    for j, seed in enumerate(SEEDS):
        arms = [a for a, spec in ARMS.items() if spec[0] == kind]
        random.Random(seed).shuffle(arms)
        for arm in arms:
            target = CACHE / f"{arm}-{seed}.npz"
            if target.exists():
                continue
            runs = [component(nodes, seed, arm, k) for k in range(2)]
            raw = [r[0] for r in runs]
            p = predict(raw, [v for d, v in nodes])
            if arm == "Original":
                assert (
                    sha256(b"".join(raw)).hexdigest() == old.loc[seed, "model_digest"]
                )
                assert np.isclose(threshold(y, p), old.loc[seed, "cut"])
            np.savez(
                target,
                left=np.frombuffer(raw[0], "u1"),
                right=np.frombuffer(raw[1], "u1"),
                y=y,
                p=p,
                first=first,
                cost=np.sum([r[1:] for r in runs], axis=0),
            )
            print(arm, seed, round(sum(r[1] for r in runs), 2), flush=True)


if __name__ == "__main__":
    import sys

    for kind in sys.argv[1:]:
        train_group(kind)
