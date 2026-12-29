"""Freeze validation decisions for all arms before computing study test scores."""

import json
from hashlib import sha256

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

from src.application.core import metrics
from src.bulk.fit import (
    ARMS,
    CACHE,
    FRESH,
    OUT,
    SEEDS,
    check,
    hashes,
    threshold,
)


def decision(y, p, cap):
    _, _, levels = precision_recall_curve(y, p)

    def above(mask):
        q = np.sort(p[mask])
        return len(q) - np.searchsorted(q, levels)

    fp = above(y == 0)
    tp = above(y == 1)
    score = 2 * tp / (tp + fp + y.sum())
    if not (fp <= cap).any():
        return float(np.nextafter(p.max(), np.float32(np.inf)))
    return float(levels[np.argmax(np.where(fp <= cap, score, -1))])


def load(arm, seed):
    with np.load(CACHE / f"{arm}-{seed}.npz") as d:
        return (
            [d[k].tobytes() for k in ["left", "right"]],
            d["y"],
            d["p"],
            d["first"],
            d["cost"],
        )


def rank(data):
    g = data.groupby(["arm", "rule"], as_index=False)[
        ["objective", "f1", "first_recall", "fp", "trees"]
    ].mean()
    base = g.query("arm=='Original' and rule=='F1'").iloc[0]
    g["eligible"] = (g.fp <= base.fp) & (g.first_recall >= base.first_recall)
    return g.sort_values(
        ["eligible", "objective", "f1", "trees", "arm", "rule"],
        ascending=[False, False, False, True, True, True],
    )


def run():
    check()
    if (OUT / "lock.json").exists():
        raise FileExistsError("Use another BULK_OUTPUT")
    rows = []
    for seed in SEEDS:
        _, y0, p0, first0, _ = load("Original", seed)
        cap = int(((p0 >= threshold(y0, p0)) & (y0 == 0)).sum())
        for arm, spec in ARMS.items():
            raw, y, p, first, (secs, up, down) = load(arm, seed)
            assert np.array_equal(y, y0) and np.array_equal(first, first0)
            for rule, cut in [("F1", threshold(y, p)), ("Limit", decision(y, p, cap))]:
                m = metrics(y, p, cut)
                assert rule != "Limit" or m["fp"] <= cap
                rows.append(
                    dict(
                        arm=arm,
                        seed=seed,
                        rule=rule,
                        cut=cut,
                        cap=cap,
                        first_recall=np.mean(p[first] >= cut),
                        objective=(m["f1"] + m["balanced_accuracy"]) / 2,
                        trees=2 * spec[1],
                        fit_s=secs,
                        upload=int(up),
                        download=int(down),
                        model_bytes=sum(map(len, raw)),
                        digest=sha256(b"".join(raw)).hexdigest(),
                        **m,
                    )
                )
    d = pd.DataFrame(rows)
    ranked = rank(d)
    win = ranked.iloc[0]
    ranked.to_csv(OUT / "selection.csv", index=False)
    d.to_csv(OUT / "validation.csv", index=False)
    doc = {
        "selected": [win.arm, win.rule],
        "arms": ARMS,
        "seeds": SEEDS,
        "fresh": FRESH,
        "hashes": hashes(),
        "validation": sha256((OUT / "validation.csv").read_bytes()).hexdigest(),
    }
    (OUT / "lock.json").write_text(json.dumps(doc, indent=2) + "\n")
    print(ranked.round(4).to_string(index=False))


if __name__ == "__main__":
    run()
