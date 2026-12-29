"""Separate selection and test stages. Never select using the test window."""

import json
from time import perf_counter

import numpy as np
import pandas as pd

from src.application.core import (
    BAG,
    CYC,
    GRID,
    OUT,
    SEEDS,
    clients,
    metrics,
    score,
    threshold,
    train,
)


def tune():
    if (OUT / "lock.json").exists():
        raise FileExistsError(
            "Keep the published lock. Use a separate output directory for a new study."
        )
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for kind in ("core", "relative"):
        nodes = clients(kind)
        for method in [BAG, CYC]:
            for seed in [211, 223]:
                preds = []
                for i, g in enumerate(GRID):
                    if g[0] != kind:
                        continue
                    raw, _ = train(nodes, method, i, seed)
                    y, p = score(nodes, raw, "validation")
                    preds.append((i, p))
                # Equal-weight same-feature ensemble candidate, identical budget for each strategy.
                for ids, p in [([i], p) for i, p in preds] + [
                    ([i for i, _ in preds], np.mean([p for _, p in preds], axis=0))
                ]:
                    cut = threshold(y, p)
                    rows.append(
                        dict(
                            method=method,
                            seed=seed,
                            ids=json.dumps(ids),
                            cut=cut,
                            **metrics(y, p, cut),
                        )
                    )
                print("Validation", kind, method, seed, flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "validation.csv", index=False)
    means = (
        d.groupby(["method", "ids"])[["f1", "balanced_accuracy", "average_precision"]]
        .mean()
        .reset_index()
    )
    means["objective"] = (means.f1 + means.balanced_accuracy) / 2
    winners = means.sort_values(
        ["objective", "average_precision", "ids"], ascending=[False, False, True]
    ).drop_duplicates("method")
    lock = {r.method: json.loads(r.ids) for r in winners.itertuples()}
    lock["security_method"] = winners.iloc[0].method
    lock["grid"] = GRID
    (OUT / "lock.json").write_text(json.dumps(lock, indent=2) + "\n")
    print(lock, flush=True)


def locked():
    lock = json.loads((OUT / "lock.json").read_text())
    assert [tuple(g) for g in lock["grid"]] == GRID
    return lock


def evaluate():
    import hashlib

    lock = locked()
    rows = []
    curves = []
    for j, seed in enumerate(SEEDS):
        for method in [BAG, CYC] if j % 2 == 0 else [CYC, BAG]:
            ids = lock[method]
            nodes = clients(
                lock.get("prefix", {}).get(method, "") + GRID[ids[0]][0], True
            )
            models = []
            costs = []
            for idx in ids:
                raw, cost = train(nodes, method, idx, seed)
                models.append(raw)
                costs.append(cost)
            y, p = ensemble(nodes, models, "validation")
            cut = threshold(y, p)
            start = perf_counter()
            y, p = ensemble(nodes, models, "test")
            infer_ms = 1000 * (perf_counter() - start)
            extra = {}
            if "variation_history_" in lock.get("prefix", {}).values():
                from src.departments.generate import DATA, TEST

                starts = []
                for node in nodes:
                    source = pd.read_csv(
                        DATA / f"{node.name}.csv",
                        usecols=["user", "date", "label"],
                        parse_dates=["date"],
                    )
                    starts.extend(
                        (
                            source.label.eq(1)
                            & source.groupby("user").label.shift().ne(1)
                        )[source.date >= TEST]
                    )
                extra = {
                    "starts": sum(starts),
                    "start_recall": (p[starts] >= cut).mean(),
                }
            rows.append(
                dict(
                    method=method,
                    seed=seed,
                    cut=cut,
                    **extra,
                    infer_ms=infer_ms,
                    model_digest=hashlib.sha256(b"".join(models)).hexdigest(),
                    prediction_digest=hashlib.sha256(p.tobytes()).hexdigest(),
                    **pd.DataFrame(costs).sum().to_dict(),
                    **metrics(y, p, cut),
                )
            )
            from sklearn.metrics import precision_recall_curve, roc_curve

            pr, re, _ = precision_recall_curve(y, p, drop_intermediate=True)
            fp, tp, _ = roc_curve(y, p)
            for name, x, z in [("PR", re, pr), ("ROC", fp, tp)]:
                curves.extend(
                    (method, seed, name, u, v) for u, v in zip(x, z, strict=True)
                )
            print("Evaluated", method, seed, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "detection.csv", index=False)
    pd.DataFrame(curves, columns=["method", "seed", "curve", "x", "y"]).to_csv(
        OUT / "curves.csv", index=False
    )


def ensemble(nodes, models, window):
    pairs = [score(nodes, raw, window) for raw in models]
    return pairs[0][0], np.mean([p for _, p in pairs], axis=0)


if __name__ == "__main__":
    import sys

    {"tune": tune, "evaluate": evaluate}[sys.argv[1]]()
