"""Evaluate the official horizontal CPU trainer on preassigned parties."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from src.evaluation.metrics import score
from src.partitioning.prepare import prepare


def export(path, out):
    with np.load(path) as data, out.open("w") as stream:
        for x, y in zip(data["x"], data["y"]):
            print(int(y), *(f"{j}:{v:.9f}" for j, v in enumerate(x, 1)), file=stream)
        return data["y"]


def run(root, c, seed, mode):
    folder = prepare(c, seed, mode)
    name = f"fedtree-{mode}"
    out = root / str(seed) / name
    out.mkdir(exist_ok=True, parents=True)
    files = []
    for i in range(1, c["clients"] + 1):
        files.append(f"p{i}.txt")
        export(folder / f"{i}.npz", out / files[-1])
    y = export(folder / "test.npz", out / "test.txt")
    config = {
        "data": ",".join(files),
        "test_data": "test.txt",
        "partition": 0,
        "mode": "horizontal",
        "n_parties": len(files),
        "privacy_tech": "none",
        "objective": "reg:logistic",
        "max_depth": c["depth"],
        "learning_rate": c["eta"],
        "n_trees": c["rounds"] * c["trees"],
        "model_path": "fedtree.model",
        "gamma": 0,
    }
    (out / "run.conf").write_text("".join(f"{k}={v}\n" for k, v in config.items()))
    exe = Path("data/FedTree/build/bin/FedTree-train").resolve()
    start = perf_counter()
    with (out / "train.log").open("w") as stream:
        subprocess.run(
            [exe, "run.conf"],
            cwd=out,
            env=dict(os.environ, OMP_NUM_THREADS="1"),
            stdout=stream,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=120,
        )
    elapsed = perf_counter() - start
    log = (out / "train.log").read_text()

    def values(key):
        return list(map(int, re.findall(key + r"=(\d+)", log)))

    assert values("actual_trees") == [config["n_trees"]]
    down = values("node_bytes")
    up = values("hist_bytes")
    assert down and len(up) == len(down) * len(files)
    p = np.loadtxt(out / "scores.txt")
    assert p.shape == y.shape and np.all((0 <= p) & (p <= 1))
    np.savez(out / "scores.npz", y=y, p=p)
    return dict(
        seed=seed,
        name=name,
        round=len(down),
        trees=config["n_trees"],
        up=sum(up),
        down=sum(down),
        bytes=sum(up) + sum(down),
        seconds=elapsed,
        model_bytes=(out / "fedtree.model").stat().st_size,
        **score(y, p, c["threshold"]),
    )


if __name__ == "__main__":
    c = json.loads(
        Path(sys.argv[1] if len(sys.argv) > 1 else "configs/default.json").read_text()
    )
    root = Path("results/main")
    rows = [run(root, c, seed, mode) for seed in c["seeds"] for mode in ["iid", "skew"]]
    pd.DataFrame(rows).to_csv(root / "fedtree.csv", index=False)
