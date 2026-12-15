"""Horizontal FedTree with explicit party files and held-out scoring."""

import os
import re
import subprocess
from pathlib import Path
from time import perf_counter

import numpy as np

BIN = Path("data/FedTree/build/bin").resolve()


def write(path, x, y=None):
    # Explicit zeros maintain the same dense matrix as the other methods.
    if y is None:
        y = np.zeros(len(x))
    fmt = "%d " + " ".join(f"{j}:%.9f" for j in range(1, x.shape[1] + 1))
    np.savetxt(path, np.column_stack((y, x)), fmt=fmt)


def invoke(folder, name, settings, curve=False):
    (folder / "params.conf").write_text(
        "".join(f"{k}={v}\n" for k, v in settings.items())
    )
    env = dict(os.environ, OMP_NUM_THREADS="1")
    env.pop("DAILY_CURVE", None)
    if curve:
        env["DAILY_CURVE"] = "1"
    log = folder / f"{name}.log"
    with log.open("w") as f:
        subprocess.run(
            [BIN / name, "params.conf"],
            cwd=folder,
            env=env,
            stdout=f,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=900,
        )
    return log.read_text()


def score_native(folder, x, curve=False):
    write(folder / "eval.txt", x)
    invoke(
        folder,
        "DailyScore",
        {
            "data": "eval.txt",
            "model_path": "fedtree.model",
            "objective": "reg:logistic",
            "privacy_tech": "none",
        },
        curve,
    )
    scores = np.loadtxt(folder / "predictions.txt").reshape(-1, len(x))[::-1]
    if not np.isfinite(scores).all():
        raise ValueError("Invalid FedTree output")
    return scores


def train_native(folder, c, shards, val, observe):
    if set(shards) != set(range(1, c["clients"] + 1)):
        raise ValueError("Party mismatch")
    names = []
    for node in sorted(shards):
        names.append(f"p{node}.txt")
        write(folder / names[-1], *shards[node].load(node))
    write(folder / "val.txt", val)
    settings = {
        "data": ",".join(names),
        "test_data": "val.txt",
        "mode": "horizontal",
        "partition": 0,
        "n_parties": len(names),
        "objective": "reg:logistic",
        "privacy_tech": "none",
        "model_path": "fedtree.model",
        "n_trees": c["tree_budget"],
        "learning_rate": c["rate"],
        "max_depth": c["depth"],
        "gamma": 0,
    }
    start = perf_counter()
    log = invoke(folder, "FedTree-train", settings)
    seconds = perf_counter() - start
    (folder / "params.conf").rename(folder / "training.conf")

    def values(key):
        return [int(v) for v in re.findall(key + r"(\d+)", log)]

    if values("#instances = ") != [shards[i].size for i in sorted(shards)] + [len(val)]:
        raise ValueError("FedTree loaded unexpected row counts")
    if values("actual_trees=") != [c["tree_budget"]]:
        raise ValueError("Wrong tree count")
    up, down = values("hist_bytes="), values("node_bytes=")
    if not down or len(up) != len(down) * len(names):
        raise ValueError("Missing party transfers")
    scores = score_native(folder, val, True)
    if len(scores) != c["tree_budget"]:
        raise ValueError("Incomplete curve")
    np.testing.assert_allclose(scores[-1], np.loadtxt(folder / "scores.txt"), atol=1e-6)
    history = [
        dict(step=i, clients=sorted(shards), **observe(p))
        for i, p in enumerate(scores, 1)
    ]
    history[-1].update(seconds=seconds, bytes=sum(up) + sum(down), exchanges=len(down))
    for path in names + ["val.txt", "eval.txt", "predictions.txt"]:
        (folder / path).unlink()
    return history
