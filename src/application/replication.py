"""One new simulated population. No fitting or recalibration on its records."""

import json
from hashlib import sha256

import numpy as np
import pandas as pd

from src.application.audit import BASE
from src.application.core import (
    BAG,
    CYC,
    GRID,
    OUT,
    SEEDS,
    clients,
    matrix,
    metrics,
    train,
    tree,
)
from src.departments.generate import PROFILES, ROOT, TEST, simulate


def run():
    if OUT.resolve() == BASE.resolve():
        raise ValueError("Use a separate output")
    pop = [simulate(site, ROOT + 1) for site in PROFILES]
    y = np.concatenate([f.loc[f.date >= TEST, "label"].to_numpy() for f in pop])
    rows = []
    for folder, version in [(BASE, "original"), (OUT, "history")]:
        lock = json.loads((folder / "lock.json").read_text())
        ref = pd.read_csv(
            folder / "detection.csv", converters={"cut": float}
        ).set_index(["method", "seed"])
        for method in (BAG, CYC):
            ids = lock[method]
            kind = lock.get("prefix", {}).get(method, "") + GRID[ids[0]][0]
            nodes = clients(kind)
            batches = [matrix(f, kind)[f.date >= TEST] for f in pop]
            for seed in SEEDS:
                models = [train(nodes, method, i, seed)[0] for i in ids]
                row = ref.loc[method, seed]
                digest = sha256(b"".join(models)).hexdigest()
                assert digest == row.model_digest
                p = np.concatenate(
                    [
                        np.mean([tree(m).inplace_predict(x) for m in models], axis=0)
                        for x in batches
                    ]
                )
                rows.append(
                    dict(
                        population=ROOT + 1,
                        version=version,
                        method=method,
                        seed=seed,
                        model_digest=digest,
                        cut=row.cut,
                        **metrics(y, p, row.cut),
                    )
                )
                print(version, method, seed, flush=True)
    pd.DataFrame(rows).to_csv(OUT / "replication.csv", index=False)


if __name__ == "__main__":
    run()
