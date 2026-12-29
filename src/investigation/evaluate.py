"""Frozen test and transfer. The evaluation never selects models."""

import json
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from src.application.core import (
    BAG,
    CYC,
    OUT,
    SEEDS,
    clients,
    matrix,
    metrics,
    threshold,
    train,
    tree,
)
from src.application.memory import Peak
from src.application.release import spec as previous
from src.application.study import ensemble, locked
from src.departments.generate import DATA, PROFILES, TEST, simulate
from src.investigation.cert import curves
from src.investigation.search import FRESH, OPTIONS, hashes, spec

REF = Path("results/18_release")


def write(name, rows, columns=None):
    pd.DataFrame(rows, columns=columns).to_csv(
        OUT / (name + ".csv"), index=False, mode="x"
    )


def validate():
    lock = locked()
    if (
        lock["populations"] != FRESH
        or lock["hashes"] != hashes()
        or [tuple(x) for x in lock["options"]] != OPTIONS
    ):
        raise ValueError("Study manifest mismatch")
    return lock


def fit(nodes, method, seed, lock, recipe):
    pairs = [
        train(nodes, method, i, seed, settings=recipe(method, i)) for i in lock[method]
    ]
    return [a for a, b in pairs], pd.DataFrame([b for a, b in pairs]).sum().to_dict()


def digest(models):
    return sha256(b"".join(models)).hexdigest()


def evaluate():
    lock = validate()
    results = []
    sites = []
    points = []
    errors = []
    models = {}
    for j, seed in enumerate(SEEDS):
        for method in [BAG, CYC] if j % 2 == 0 else [CYC, BAG]:
            kind = lock["kinds"][method]
            nodes = clients(kind, True)
            monitor = Peak()
            raw, cost = fit(nodes, method, seed, lock, spec)
            cut = threshold(*ensemble(nodes, raw, "validation"))
            start = perf_counter()
            y, p = ensemble(nodes, raw, "test")
            ms = 1000 * (perf_counter() - start)
            row = dict(
                method=method,
                seed=seed,
                kind=kind,
                cut=cut,
                infer_ms=ms,
                model_digest=digest(raw),
                prediction_digest=sha256(p.tobytes()).hexdigest(),
                **monitor.finish(),
                **cost,
                **metrics(y, p, cut),
            )
            models["new", method, seed] = (kind, raw, cut)
            results.append(row)
            points.extend(curves(y, p, method, seed))
            start = 0
            for node in nodes:
                f = pd.read_csv(
                    DATA / f"{node.name}.csv",
                    usecols=["date", "user", "scenario", "label"],
                )
                continued = f.groupby("user").label.shift(fill_value=0).astype(bool)
                t = f.date >= TEST
                end = start + t.sum()
                q = p[start:end]
                np.testing.assert_array_equal(y[start:end], f.label[t])
                np.testing.assert_array_equal(f.user[t], node.events.user)
                sites.append(
                    dict(
                        method=method,
                        seed=seed,
                        site=node.name,
                        **metrics(y[start:end], q, cut),
                    )
                )
                for sc in [1, 2, 3]:
                    for stage, mask in [
                        ("first", ~continued),
                        ("continued", continued),
                    ]:
                        use = (mask & f.scenario.eq(sc))[t].to_numpy()
                        errors.append(
                            [
                                method,
                                seed,
                                node.name,
                                sc,
                                stage,
                                use.sum(),
                                (q[use] >= cut).sum(),
                            ]
                        )
                start = end
            assert start == len(y)
            print(method, seed, row["f1"], flush=True)
    write("detection", results)
    write("departments", sites)
    write("curves", points, ["method", "seed", "curve", "x", "y"])
    write(
        "errors",
        errors,
        ["method", "seed", "site", "scenario", "stage", "positive", "caught"],
    )
    # Regenerate earlier models only for the paired external assessment.
    old = json.loads((REF / "lock.json").read_text())
    for r in pd.read_csv(REF / "detection.csv", converters={"cut": float}).itertuples():
        nodes = clients(r.kind, False)
        raw, _ = fit(nodes, r.method, r.seed, old, previous)
        assert (
            digest(raw) == r.model_digest
            and threshold(*ensemble(nodes, raw, "validation")) == r.cut
        )
        models["baseline", r.method, r.seed] = (r.kind, raw, r.cut)
    replicas = []
    for pop in FRESH:
        scores = {k: [] for k in models}
        lab = []
        for site in PROFILES:
            f = simulate(site, pop)
            ix = f.date >= TEST
            lab.append(f.label[ix].to_numpy())
            local = {
                kind: matrix(f, kind)[ix]
                for kind in sorted({v[0] for v in models.values()})
            }
            for k, (kind, raw, cut) in models.items():
                scores[k].append(
                    np.mean([tree(m).inplace_predict(local[kind]) for m in raw], axis=0)
                )
        for k, (_, raw, cut) in models.items():
            version, method, seed = k
            replicas.append(
                dict(
                    population=pop,
                    version=version,
                    method=method,
                    seed=seed,
                    cut=cut,
                    model_digest=digest(raw),
                    **metrics(np.concatenate(lab), np.concatenate(scores[k]), cut),
                )
            )
        print("Population", pop, flush=True)
    write("replication", replicas)


if __name__ == "__main__":
    evaluate()
