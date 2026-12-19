"""Fixed 40/120 tree references for contextual XGBoost ranking comparisons."""

import json

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score

from src.evaluation.metrics import score
from src.models.train import tree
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
from src.unified.learning import train
from src.unified.split import Shard, fingerprint


def main():
    torch.set_num_threads(1)
    extra = context()
    locked = []
    for mode in ["pooled", *MODES]:
        method = "XGBoost" if mode == "pooled" else "FedXgbCyclic"
        for seed in SEEDS:
            base = partition(seed, "iid" if mode == "pooled" else mode)
            folder = OUT / method / mode / str(seed)
            folder.mkdir(exist_ok=True, parents=True)
            shards = {}
            for node in [0] if mode == "pooled" else NODES:
                path = OUT / "shards" / mode / str(seed) / f"{node}.npz"
                if node == 0:
                    path = folder / "pooled.npz"
                    with np.load(base / "0.npz") as z:
                        np.savez(
                            path, x=augment(base / "0.npz", z["x"], extra), y=z["y"]
                        )
                with np.load(path) as z:
                    shards[node] = Shard(node, path, fingerprint(path), len(z["y"]))
            with np.load(base / "val.npz") as z:
                x, y = augment(base / "val.npz", z["x"], extra), z["y"]

            def observe(model, x=x, y=y, folder=folder):
                n = model.num_boosted_rounds()
                if n not in (40, 120):
                    return {}
                p = model.inplace_predict(x)
                model.save_model(folder / f"{n}.ubj")
                return {
                    "threshold": threshold(y, p),
                    "val_ap": float(average_precision_score(y, p)),
                }

            cfg = {
                "method": method,
                "clients": 5,
                "weight": 5,
                "rate": 0.4,
                "depth": 5,
                "seed": seed,
                "tree_budget": 120,
            }
            _, h = train(cfg, shards, 48, observe)
            for n in (40, 120):
                r = h[n - 1]
                locked.append(
                    dict(
                        method=method,
                        seed=seed,
                        mode=mode,
                        trees=n,
                        **{
                            k: r[k] for k in ("threshold", "val_ap", "bytes", "seconds")
                        },
                    )
                )
            print(method, mode, seed, flush=True)
    (OUT / "references.json").write_text(json.dumps(locked, indent=2))
    extra = context(test=True)
    for row in locked:
        m, s, n = row["mode"], row["seed"], row["trees"]
        path = partition(s, "iid" if m == "pooled" else m) / "test.npz"
        model = tree((OUT / row["method"] / m / str(s) / f"{n}.ubj").read_bytes())
        with np.load(path) as z:
            p = model.inplace_predict(augment(path, z["x"], extra))
            row.update(score(z["y"], p, row["threshold"]))
            for k in (1, 2, 3):
                row[f"recall{k}"] = (p[z["scenario"] == k] >= row["threshold"]).mean()
    pd.DataFrame(locked).to_csv(PUBLIC / "references.csv", index=False)


if __name__ == "__main__":
    main()
