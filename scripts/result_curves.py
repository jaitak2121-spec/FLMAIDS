"""Optional restricted replay of saved checkpoints. Only mean curves leave the host."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.paper.evaluate import FRAME, H, P, R, metrics, trace, tree
from src.security.target import matrix

OUT = Path("results/02_centralized_and_federated_models")


def replay():
    f = pd.read_parquet(FRAME)
    test = f.date.ge(H["test"]).to_numpy()
    x = np.ascontiguousarray(matrix(f)[test, :48])
    s = f.scenario.to_numpy()[test]
    y = (s > 0).astype(int)
    ids = f.user[test].tolist()
    results = pd.read_csv(
        P / "models.csv", converters={"raw": float, "cut": float}
    ).query("window=='full'")
    cohort = []
    records = []
    for r in results.itertuples():
        assert r.features == x.shape[1]
        model = tree((R / f"{r.name}_{r.seed}.ubj").read_bytes())
        p = model.inplace_predict(x)
        risk = trace(ids, p, r.raw, H["alpha"])
        measured = metrics(y, risk, r.cut, s)
        for key in ["tp", "tn", "fp", "fn", "pr_auc", "roc_auc", "ap", "balanced"]:
            np.testing.assert_allclose(
                measured[key], getattr(r, key), atol=1e-12, rtol=0
            )
        accounts = np.asarray(ids)
        cases = set(accounts[y == 1])
        detected = set(accounts[(y == 1) & (risk >= r.cut)])
        cohort.append(
            {
                "model": r.name,
                "seed": r.seed,
                "malicious_accounts": len(cases),
                "detected_accounts": len(detected),
                "malicious_days": int(y.sum()),
                "detected_days": int(measured["tp"]),
            }
        )
        pr, rc, _ = precision_recall_curve(y, risk)
        fp, tp, _ = roc_curve(y, risk, drop_intermediate=False)
        for curve, a, b in [("PR", rc[::-1], pr[::-1]), ("ROC", fp, tp)]:
            grid = np.linspace(0, 1, 1001)
            i = np.searchsorted(a, grid, side="right") - 1
            # Maximum ordinate at equal abscissa. Linear interpolation along segments.
            j = np.minimum(i + 1, len(a) - 1)
            w = (grid - a[i]) / np.maximum(a[j] - a[i], 1e-16)
            values = b[i] + w * (b[j] - b[i])
            records.append(
                pd.DataFrame(
                    {
                        "model": r.name,
                        "curve": curve,
                        "seed": r.seed,
                        "x": grid,
                        "y": values,
                    }
                )
            )
    assert len(records) == 80
    pd.DataFrame(cohort).to_csv(OUT / "accounts.csv", index=False)
    stats = (
        pd.concat(records)
        .groupby(["model", "curve", "x"])
        .y.agg(["mean", "std", "count"])
        .reset_index()
    )
    assert stats["count"].eq(10).all()
    stats.to_csv(OUT / "curves.csv", index=False, float_format="%.10g")
    print(
        "All 40 risk sequences match both AUCs, AP, balanced accuracy and confusion counts."
    )


if __name__ == "__main__":
    replay()
