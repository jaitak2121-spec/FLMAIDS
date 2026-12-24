"""Fixed follow-up controls on the same history features. No test-based tuning."""

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from src.evaluation.metrics import score
from src.unified.bagging import (
    MODES,
    NODES,
    OUT,
    SEEDS,
    augment,
    context,
    partition,
    threshold,
)
from src.unified.bagging_report import PUBLIC
from src.unified.native import train_native, write
from src.unified.split import Shard, fingerprint


class Weighted(Shard):
    def load(self, requested):
        x, y = super().load(requested)
        return np.repeat(x, 1 + 4 * y, axis=0), np.repeat(y, 1 + 4 * y)


def control(mode, seed, extra):
    folder = OUT / "FedTree" / mode / str(seed)
    folder.mkdir(exist_ok=True, parents=True)
    base = partition(seed, mode)
    shards = {}
    for node in NODES:
        path = OUT / "shards" / mode / str(seed) / f"{node}.npz"
        with np.load(path) as z:
            count = len(z["y"])
            size = count + 4 * int(z["y"].sum())
        with np.load(base / f"{node}.npz") as orig:
            np.testing.assert_array_equal(orig["y"], np.load(path)["y"])
            np.testing.assert_array_equal(
                augment(base / f"{node}.npz", orig["x"], extra), np.load(path)["x"]
            )
        shard = Weighted(node, path, fingerprint(path), count)
        # Native loader checks the row count after integer weighting.
        shards[node] = Party(shard, size)
    with np.load(base / "val.npz") as z:
        val = augment(base / "val.npz", z["x"], extra)
        y = z["y"]
    records = []

    def observe(p):
        if len(records) + 1 in (40, 120):
            records.append(
                {
                    "threshold": threshold(y, p),
                    "val_ap": float(average_precision_score(y, p)),
                }
            )
        else:
            records.append({})
        return {}

    history = train_native(
        folder,
        {"clients": 5, "tree_budget": 120, "rate": 0.4, "depth": 5},
        shards,
        val,
        observe,
    )
    rows = []
    for n in (40, 120):
        r = dict(
            method="FedTreeHistory", mode=mode, seed=seed, trees=n, **records[n - 1]
        )
        if n == 120:
            r.update(
                {key: history[-1][key] for key in ["seconds", "bytes", "exchanges"]}
            )
        rows.append(r)
    (folder / "locked.json").write_text(json.dumps(rows, indent=2))
    print(mode, seed, rows, flush=True)


class Party:
    def __init__(self, shard, size):
        self.shard = shard
        self.size = size

    def load(self, node):
        return self.shard.load(node)


def paired_predictions(folder, x):
    # Skip all unused tree prefixes and isolate temporary input and predictions.
    with TemporaryDirectory(dir=OUT) as tmp:
        tmp = Path(tmp)
        write(tmp / "eval.txt", x)
        (tmp / "params.conf").write_text(
            "data=eval.txt\nmodel_path="
            + str((folder / "fedtree.model").resolve())
            + "\nobjective=reg:logistic\nprivacy_tech=none\n"
        )
        with (tmp / "scoring.log").open("w") as log:
            subprocess.run(
                [(OUT / "PairedScore").resolve(), "params.conf"],
                cwd=tmp,
                env=dict(os.environ, OMP_NUM_THREADS="1", DAILY_CURVE="1"),
                stdout=log,
                stderr=log,
                check=True,
            )
        pred = np.loadtxt(tmp / "predictions.txt").reshape(2, len(x))
        assert np.isfinite(pred).all()
        return {120: pred[0], 40: pred[1]}


def main():
    extra = context()
    jobs = [(m, s) for m in MODES for s in SEEDS]
    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = [
            pool.submit(control, m, s, extra)
            for m, s in jobs
            if not (OUT / "FedTree" / m / str(s) / "locked.json").exists()
        ]
        for task in tasks:
            task.result()
    extra = context(test=True)

    def evaluate_one(m, s):
        folder = OUT / "FedTree" / m / str(s)
        rows = json.loads((folder / "locked.json").read_text())
        path = partition(s, m) / "test.npz"
        with np.load(path) as z:
            x, y, scenario = augment(path, z["x"], extra), z["y"], z["scenario"]
        valpath = partition(s, m) / "val.npz"
        with np.load(valpath) as z:
            vp = paired_predictions(folder, augment(valpath, z["x"], extra))
            for r in rows:
                np.testing.assert_allclose(
                    threshold(z["y"], vp[r["trees"]]),
                    r["threshold"],
                    rtol=0,
                    atol=1e-10,
                )
                np.testing.assert_allclose(
                    average_precision_score(z["y"], vp[r["trees"]]), r["val_ap"]
                )
        pred = paired_predictions(folder, x)
        for r in rows:
            p = pred[r["trees"]]
            r.update(score(y, p, r["threshold"]))
            for k in (1, 2, 3):
                r[f"recall{k}"] = (p[scenario == k] >= r["threshold"]).mean()

        print(m, s, [(r["trees"], r["f1"]) for r in rows], flush=True)
        return rows

    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = [pool.submit(evaluate_one, m, s) for m, s in jobs]
        result = [r for t in tasks for r in t.result()]
    pd.DataFrame(result).to_csv(PUBLIC / "fedtree.csv", index=False)


if __name__ == "__main__":
    main()
