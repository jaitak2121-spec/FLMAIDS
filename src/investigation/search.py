"""Predeclare a balanced search and reserve three new generative replicates."""

import json
from hashlib import sha256
from itertools import combinations

import numpy as np
import pandas as pd

from src.application.core import (
    BAG,
    CYC,
    GRID,
    OUT,
    clients,
    metrics,
    score,
    threshold,
    train,
)
from src.departments.generate import DATA, PROFILES

# depth, positive weight, effective learning rate, local steps, contribution rule
OPTIONS = [
    (3, 2, 0.08, 1, "equal"),
    (5, 10, 0.08, 1, "equal"),
    (4, 1, 0.12, 1, "equal"),
    (4, 5, 0.08, 2, "equal"),
    (4, 5, 0.08, 1, "sqrt_size"),
    (4, 5, 0.08, 1, "equal"),
]
KINDS = ["profile", "channel", "augmented"]
FRESH = [20260811, 20260812, 20260813]


def spec(method, i):
    d, w, r, k, rule = OPTIONS[i]
    return rule, d, w, r * (5 if method == BAG else 1), k


def hashes():
    return {n: sha256((DATA / f"{n}.csv").read_bytes()).hexdigest() for n in PROFILES}


def rank(df):
    avg = df.groupby(["method", "kind", "a", "b"], as_index=False)[
        ["objective", "pr_auc"]
    ].mean()
    return avg.sort_values(
        ["objective", "pr_auc", "kind", "a", "b"],
        ascending=[False, False, True, True, True],
    ).drop_duplicates("method")


def run():
    if "20_investigation" not in str(OUT) and not OUT.name.startswith("inquiry-"):
        raise ValueError("Set FLMAIDS_OUTPUT to a new investigation path")
    OUT.mkdir(exist_ok=True, parents=True)
    if (OUT / "lock.json").exists():
        raise FileExistsError("Use an empty folder")
    rows = []
    for kind in KINDS:
        nodes = clients(kind)
        assert all(set(n.windows) == {"validation"} for n in nodes)
        for seed in (211, 223):
            for m in (BAG, CYC):
                ps = []
                for i in range(len(OPTIONS)):
                    model, _ = train(nodes, m, i, seed, settings=spec(m, i))
                    y, p = score(nodes, model, "validation")
                    ps.append(p)
                for a, b in combinations(range(len(ps)), 2):
                    p = np.mean([ps[a], ps[b]], axis=0)
                    cut = threshold(y, p)
                    q = metrics(y, p, cut)
                    rows.append(
                        dict(
                            method=m,
                            kind=kind,
                            seed=seed,
                            a=a,
                            b=b,
                            cut=cut,
                            objective=(q["balanced_accuracy"] + q["f1"]) / 2,
                            **q,
                        )
                    )
                print(kind, seed, m, flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "validation.csv", index=False, mode="x")
    winners = rank(d)
    lock = {
        "study": "inquiry",
        "grid": GRID,
        "options": OPTIONS,
        "kinds": {},
        "populations": FRESH,
        "hashes": hashes(),
        "security_method": winners.iloc[0].method,
    }
    for r in winners.itertuples():
        lock[r.method] = [r.a, r.b]
        lock["kinds"][r.method] = r.kind
    with (OUT / "lock.json").open("x") as file:
        json.dump(lock, file, indent=2)
    print(winners)


if __name__ == "__main__":
    run()
