"""Independent validation and forensic replay for the five-site experiment."""

import json
from pathlib import Path

import pandas as pd

from src.application.core import BAG, CYC, GRID, OUT, clients, metrics, threshold, train
from src.application.study import ensemble

BASE = Path("results/15_application")


def select():
    if OUT.resolve() == BASE.resolve() or (OUT / "lock.json").exists():
        raise FileExistsError("Set FLMAIDS_OUTPUT to a new folder")
    OUT.mkdir(exist_ok=True, parents=True)
    lock = json.loads((BASE / "lock.json").read_text())
    lock["prefix"] = {}
    rows = []
    for method in (BAG, CYC):
        ids = lock[method]
        scores = {}
        for prefix in ("", "history_"):
            nodes = clients(prefix + GRID[ids[0]][0])
            assert all("test" not in n.windows for n in nodes)
            for seed in (211, 223):
                models = [train(nodes, method, i, seed)[0] for i in ids]
                y, p = ensemble(nodes, models, "validation")
                cut = threshold(y, p)
                stats = metrics(y, p, cut)
                obj = (stats["balanced_accuracy"] + stats["f1"]) / 2
                rows.append(
                    dict(
                        method=method,
                        features=prefix or "original",
                        seed=seed,
                        cut=cut,
                        objective=obj,
                        **stats,
                    )
                )
                scores[prefix] = scores.get(prefix, 0) + obj / 2
        lock["prefix"][method] = max(scores, key=scores.get)
        print(method, scores, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "validation.csv", index=False)
    (OUT / "lock.json").write_text(json.dumps(lock, indent=2) + "\n")


if __name__ == "__main__":
    select()
