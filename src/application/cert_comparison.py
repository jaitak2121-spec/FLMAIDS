"""Paired replay of the frozen CERT blend and its fixed-rate sequential counterpart."""

import os
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from src.application.memory import Peak
from src.paper.blend import NAMES, check
from src.paper.merge import merge_round
from src.security.policy import trace
from src.security.target import CONFIGS, PLUS, SEEDS, pick
from src.team.models import BAG, config, load, metrics, sites, threshold, train, tree
from src.validation.bench import CYC

DEST = Path(os.environ.get("FLMAIDS_OUTPUT", "results/17_review"))


def run(*, observer=None):
    if (DEST / "cert.csv").exists():
        raise FileExistsError("Choose a new review directory")
    DEST.mkdir(exist_ok=True, parents=True)
    ref, lock = check()
    f, tr, v, t, xs = load()
    y = f.scenario.gt(0).to_numpy("int32")
    rows = []
    for j, seed in enumerate(SEEDS):
        ids = sites(f, tr, seed)
        for method in [BAG, CYC] if j % 2 == 0 else [CYC, BAG]:
            monitor = Peak()
            infer_ms = 0
            costs = []
            preds = []
            for name in NAMES:
                x = xs[2 if name in PLUS else 1 if name in CONFIGS else 0]
                cfg = config(name, y[tr])
                # Match actual per-tree shrinkage after the Bagging worker divisor.
                cfg.update(rate=0.4 if method == BAG else 0.08, merge=merge_round)
                raw, _, m = train(
                    method, [(x[i], y[i]) for i in ids], (x[v], y[v]), seed, cfg
                )
                costs.append(m)
                val_pred = tree(raw).inplace_predict(x[v])
                batch = x[t]
                start = perf_counter()
                prediction = tree(raw).inplace_predict(batch)
                infer_ms += 1000 * (perf_counter() - start)
                preds.append(np.concatenate([val_pred, prediction]))
            totals = pd.DataFrame(costs).sum()
            assert totals.updates == 900 and totals.exposures == 180 * tr.sum()
            val, test = np.split(np.mean(preds, axis=0), [v.sum()])
            raw = threshold(y[v], val)
            cut = pick(y[v], trace(f.user[v], val, raw, 0.75), 2)
            risk = trace(f.user[t], test, raw, 0.75)
            stats = metrics(y[t], risk, cut, f.scenario.to_numpy()[t])
            if observer is not None:
                observer(method, seed, y[t], risk)
            if method == BAG:
                assert raw == lock.loc[seed, "raw"] and cut == lock.loc[seed, "cut"]
                for k in (
                    "tp",
                    "fp",
                    "tn",
                    "fn",
                    "balanced",
                    "f1",
                    "pr_auc",
                    "roc_auc",
                ):
                    np.testing.assert_allclose(
                        stats[k], ref.loc[seed, k], atol=1e-12, rtol=0
                    )
                cache = Path("results/blend") / f"{seed}.npy"
                if cache.exists():
                    np.testing.assert_array_equal(test, np.load(cache))
            rows.append(
                dict(
                    method=method,
                    seed=seed,
                    raw=raw,
                    cut=cut,
                    trees=900,
                    steps=int(totals.rounds),
                    train_s=totals.seconds,
                    infer_ms=infer_ms,
                    **monitor.finish(),
                    payload_bytes=int(totals.payload),
                    model_bytes=int(totals.model_bytes),
                    **stats,
                )
            )
            print(seed, method, totals.seconds, flush=True)
    pd.DataFrame(rows).to_csv(DEST / "cert.csv", index=False, mode="x")


if __name__ == "__main__":
    run()
