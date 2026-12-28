"""Offline screening only. Pooled baselines are excluded from the live application."""

from time import perf_counter

import numpy as np
import pandas as pd
import torch

from src.application.core import OUT, SEEDS, metrics, tree
from src.departments.benchmark import load, pooled
from src.validation.bench import AVG, DEFAULT, MLP, PROX, XGB, infer, loadnet, train


def main():
    torch.set_num_threads(1)
    shards, _ = load()
    train_parts = {k: v["train"] for k, v in shards.items()}
    valid = pooled({k: v["validation"] for k, v in shards.items()})
    test = pooled({k: v["test"] for k, v in shards.items()})
    # Training-only aggregate moments for the neural controls.
    n = sum(len(x) for x, _ in train_parts.values())
    mean = sum(x.astype(float).sum(0) for x, _ in train_parts.values()) / n
    sd = np.sqrt(
        np.maximum(
            sum((x.astype(float) ** 2).sum(0) for x, _ in train_parts.values()) / n
            - mean**2,
            1e-8,
        )
    )

    def norm(pair):
        x, y = pair
        return ((x - mean) / sd).astype("f"), y

    rows = []
    for seed in SEEDS:
        for name in [XGB, MLP, AVG, PROX]:
            parts = (
                [pooled(train_parts)]
                if name in [XGB, MLP]
                else list(train_parts.values())
            )
            val = valid
            data = test
            if name != XGB:
                parts = list(map(norm, parts))
                val = norm(valid)
                data = norm(test)
            raw, _, info = train(name, parts, val, seed, DEFAULT)
            model = tree(raw) if name == XGB else loadnet(raw)
            start = perf_counter()
            p = infer(model, data[0])
            ms = 1000 * (perf_counter() - start)
            cut = info["threshold"]
            rows.append(
                dict(
                    method=name,
                    seed=seed,
                    cut=cut,
                    model_bytes=len(raw),
                    payload=info["payload"],
                    train_s=info["seconds"],
                    infer_ms=ms,
                    **metrics(data[1], p, cut),
                )
            )
            print(name, seed, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "controls.csv", index=False)


if __name__ == "__main__":
    main()
