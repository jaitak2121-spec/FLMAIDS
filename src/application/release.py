"""Two equal searches with a locked two-component budget. Synthetic clients only."""

import json
from hashlib import sha256
from itertools import combinations
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.application.core import (
    BAG,
    CYC,
    GRID,
    OUT,
    SEEDS,
    clients,
    matrix,
    metrics,
    score,
    threshold,
    train,
    tree,
)
from src.application.memory import Peak
from src.application.study import ensemble, locked
from src.departments.generate import PROFILES, TEST, simulate

# Depth, positive weight, per-tree learning rate, local trees per contact.
OPTIONS = [
    (3, 2, 0.08, 1),
    (4, 5, 0.10, 2),
    (5, 10, 0.08, 1),
    (6, 15, 0.12, 2),
    (4, 2, 0.16, 2),
]
KINDS = ["variation_history_core", "profile"]
NEW_POP = 20260703


def spec(method, idx):
    d, w, rate, local = OPTIONS[idx]
    return ("release", d, w, rate * (5 if method == BAG else 1), local)


def select():
    if (OUT / "lock.json").exists():
        raise FileExistsError("Use a new directory")
    OUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for kind in KINDS:
        nodes = clients(kind)
        assert all(set(n.windows) == {"validation"} for n in nodes)
        for seed in (211, 223):
            for method in (BAG, CYC):
                predictions = []
                for idx in range(len(OPTIONS)):
                    raw, _ = train(nodes, method, idx, seed, settings=spec(method, idx))
                    y, p = score(nodes, raw, "validation")
                    predictions.append(p)
                for a, b in combinations(range(len(OPTIONS)), 2):
                    p = np.mean([predictions[a], predictions[b]], axis=0)
                    cut = threshold(y, p)
                    m = metrics(y, p, cut)
                    rows.append(
                        dict(
                            method=method,
                            kind=kind,
                            seed=seed,
                            a=a,
                            b=b,
                            cut=cut,
                            objective=(m["balanced_accuracy"] + m["f1"]) / 2,
                            **m,
                        )
                    )
                print(kind, method, seed, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "validation.csv", index=False, mode="x")
    means = df.groupby(["method", "kind", "a", "b"], as_index=False)[
        ["objective", "pr_auc"]
    ].mean()
    best = means.sort_values(
        ["objective", "pr_auc", "kind", "a", "b"],
        ascending=[False, False, True, True, True],
    ).drop_duplicates("method")
    lock = {
        "grid": GRID,
        "options": OPTIONS,
        "kinds": {},
        "population": NEW_POP,
        "security_method": best.iloc[0].method,
    }
    for r in best.itertuples():
        lock[r.method] = [r.a, r.b]
        lock["kinds"][r.method] = r.kind
    with (OUT / "lock.json").open("x") as out:
        json.dump(lock, out, indent=2)
    print(best)


def evaluate():
    lock = locked()
    assert [tuple(g) for g in lock["options"]] == OPTIONS and lock[
        "population"
    ] == NEW_POP
    results = []
    curves = []
    external = []
    sites = []
    for j, seed in enumerate(SEEDS):
        for method in [BAG, CYC] if j % 2 == 0 else [CYC, BAG]:
            kind = lock["kinds"][method]
            nodes = clients(kind, True)
            monitor = Peak()
            models = []
            costs = []
            for i in lock[method]:
                model, cost = train(nodes, method, i, seed, settings=spec(method, i))
                models.append(model)
                costs.append(cost)
            cut = threshold(*ensemble(nodes, models, "validation"))
            start = perf_counter()
            y, p = ensemble(nodes, models, "test")
            ms = 1000 * (perf_counter() - start)
            row = dict(
                method=method,
                seed=seed,
                kind=kind,
                cut=cut,
                infer_ms=ms,
                model_digest=sha256(b"".join(models)).hexdigest(),
                prediction_digest=sha256(p.tobytes()).hexdigest(),
                **monitor.finish(),
                **pd.DataFrame(costs).sum().to_dict(),
                **metrics(y, p, cut),
            )
            results.append(row)
            start = 0
            for n in nodes:
                end = start + len(n.events)
                sites.append(
                    dict(
                        method=method,
                        seed=seed,
                        site=n.name,
                        **metrics(y[start:end], p[start:end], cut),
                    )
                )
                start = end
            assert start == len(y)
            pr, re, _ = precision_recall_curve(y, p, drop_intermediate=True)
            fp, tp, _ = roc_curve(y, p)
            for name, x, z in [("PR", re, pr), ("ROC", fp, tp)]:
                curves.extend(
                    (method, seed, name, u, v) for u, v in zip(x, z, strict=True)
                )
            # Forward scoring only. No test or replication choices.
            ys = []
            ps = []
            for site in PROFILES:
                f = simulate(site, NEW_POP)
                ix = f.date >= TEST
                x = matrix(f, kind)[ix]
                ps.append(np.mean([tree(m).inplace_predict(x) for m in models], axis=0))
                ys.append(f.label[ix].to_numpy())
            external.append(
                dict(
                    method=method,
                    seed=seed,
                    population=NEW_POP,
                    cut=cut,
                    model_digest=row["model_digest"],
                    **metrics(np.concatenate(ys), np.concatenate(ps), cut),
                )
            )
            print(seed, method, flush=True)
    for name, rows in [
        ("detection", results),
        ("replication", external),
        ("departments", sites),
    ]:
        pd.DataFrame(rows).to_csv(OUT / f"{name}.csv", index=False, mode="x")
    pd.DataFrame(curves, columns=["method", "seed", "curve", "x", "y"]).to_csv(
        OUT / "curves.csv", index=False, mode="x"
    )


if __name__ == "__main__":
    import sys

    {"select": select, "evaluate": evaluate}[sys.argv[1]]()
