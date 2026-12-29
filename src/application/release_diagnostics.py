"""Reproduce locked models once for validation prefix curves and scenario counts only."""

from hashlib import sha256

import numpy as np
import pandas as pd
from sklearn.metrics import auc, precision_recall_curve

from src.application.core import DATA, OUT, clients, train, tree
from src.application.release import spec
from src.application.study import ensemble, locked
from src.departments.generate import TEST


def run():
    lock = locked()
    records = []
    scenarios = []
    for row in pd.read_csv(
        OUT / "detection.csv", converters={"cut": float}
    ).itertuples():
        nodes = clients(row.kind, True)
        models = [
            train(nodes, row.method, i, row.seed, settings=spec(row.method, i))[0]
            for i in lock[row.method]
        ]
        assert sha256(b"".join(models)).hexdigest() == row.model_digest
        y, p = ensemble(nodes, models, "test")
        assert sha256(p.tobytes()).hexdigest() == row.prediction_digest

        # Labels and scenario numbers join only after all predictions are frozen.
        def scenario(node):
            f = pd.read_csv(DATA / f"{node.name}.csv", parse_dates=["date"])
            return f.scenario[f.date >= TEST].to_numpy()

        s = np.concatenate([scenario(n) for n in nodes])
        np.testing.assert_array_equal(s > 0, y)
        for k in (1, 2, 3):
            scenarios.append(
                [
                    row.method,
                    row.seed,
                    k,
                    (s == k).sum(),
                    ((s == k) & (p >= row.cut)).sum(),
                ]
            )
        val = np.concatenate([n.windows["validation"][1] for n in nodes])
        trees = list(map(tree, models))
        for i in range(5, 121, 5):
            pred = np.mean(
                [
                    np.concatenate(
                        [
                            m.inplace_predict(
                                n.windows["validation"][0], iteration_range=(0, i)
                            )
                            for n in nodes
                        ]
                    )
                    for m in trees
                ],
                axis=0,
            )
            precision, recall, _ = precision_recall_curve(val, pred)
            records.append(
                [
                    row.method,
                    row.seed,
                    i * 2,
                    int(row.steps * i / 120),
                    auc(recall, precision),
                ]
            )
        print(row.method, row.seed, flush=True)
    pd.DataFrame(
        records, columns=["method", "seed", "trees", "steps", "validation_pr_auc"]
    ).to_csv(OUT / "prefix.csv", index=False, mode="x")
    pd.DataFrame(
        scenarios, columns=["method", "seed", "scenario", "positives", "caught"]
    ).to_csv(OUT / "scenarios.csv", index=False, mode="x")


if __name__ == "__main__":
    run()
