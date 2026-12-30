"""Validation-only selection and fixed external replays, with no changes to deployment."""

import json
import os
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

from src.application.core import BAG, CYC, SEEDS, Department, train, tree
from src.bulk.features import build
from src.bulk.fit import check, onset, xview
from src.departments.generate import DATA, FEATURES, PROFILES, TEST, VALID, simulate
from src.investigation.search import spec

OUT = Path(os.getenv("EDITION", "results/22_edition"))
OUT.mkdir(exist_ok=True, parents=True)
FRESH = [20310401, 20310402, 20310403]


def metrics(y, p, c):
    a = p >= c
    tn, fp, fn, tp = np.bincount(2 * y + a, minlength=4)
    r = tp / max(1, tp + fn)
    f = fp / max(1, fp + tn)
    return {
        "accuracy": (tn + tp) / len(y),
        "balanced": (1 + r - f) / 2,
        "precision": tp / max(tp + fp, 1),
        "recall": r,
        "f1": 2 * tp / max(1, 2 * tp + fp + fn),
        "fpr": f,
        "ap": average_precision_score(y, p),
        "roc": roc_auc_score(y, p),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
    }


def choose(y, p, beta):
    prec, r, t = precision_recall_curve(y, p)
    b = beta**2
    return float(
        t[np.argmax(((1 + b) * prec * r / np.maximum(b * prec + r, 1e-10))[:-1])]
    )


def vectors(f, kind):
    safe = f[["date", "user", *FEATURES]]
    if kind == "profile":
        return xview(safe, kind)
    _, signal = build(safe)
    # Short-lived joint extremes in related channels. No future or hidden inputs.
    v = signal.filter(regex="_residual$").clip(lower=0, upper=20)
    z = pd.DataFrame(index=f.index)
    for a, b in [("file", "Connect"), ("email", "attachments"), ("http", "Logon")]:
        strength = np.sqrt(v[a + "_residual"] * v[b + "_residual"])
        for d in (1, 2, 3):
            prev = strength.groupby(f.user).shift(d, fill_value=0)
            z[a + str(d)] = np.minimum(strength, prev)
        z[a + "late"] = strength * v.off_residual
    return np.column_stack([signal, z]).astype("f")


def frames(pop=None):
    for name in PROFILES:
        f = (
            simulate(name, pop)
            if pop
            else pd.read_csv(DATA / f"{name}.csv", parse_dates=["date"])
        )
        assert f.department.eq(name).all() and f.user.str.startswith(name + "-").all()
        assert (f.label == f.scenario.gt(0)).all()
        yield name, f


def fit():
    check()
    lock = json.loads(Path("results/20_investigation/lock.json").read_text())
    parts = {}
    y = []
    for name, f in frames():
        f = f[f.date < TEST].copy()
        t = f.date < VALID
        y.extend(f.label[~t])
        for kind in ["profile", "sequence"]:
            x = vectors(f, kind)
            np.testing.assert_array_equal(x[t], vectors(f.loc[t], kind))
            node = Department.__new__(Department)
            node.name = name
            node.data = xgb.DMatrix(x[t], label=f.label[t], nthread=1)
            parts.setdefault(kind, []).append((node, x[~t]))
    y = np.array(y)
    rows = []
    costs = []
    models = {}
    for seed in SEEDS:
        for method in [BAG, CYC]:
            models[method, seed] = {}
            ps = []
            for kind, nodes in parts.items():
                pair = []
                cost = []
                for i in lock[method]:
                    raw, m = train(
                        [n for n, x in nodes], method, i, seed, settings=spec(method, i)
                    )
                    pair.append(raw)
                    cost.append(m)
                costs.append(
                    dict(
                        method=method, seed=seed, kind=kind, **pd.DataFrame(cost).sum()
                    )
                )
                models[method, seed][kind] = pair
                ps.append(
                    np.mean(
                        [
                            np.concatenate(
                                [tree(r).inplace_predict(x) for _, x in nodes]
                            )
                            for r in pair
                        ],
                        axis=0,
                    )
                )
            for mix in [0, 0.25, 0.5, 0.75, 1]:
                p = (1 - mix) * ps[0] + mix * ps[1]
                for beta in [1, 1.25, 1.5]:
                    c = choose(y, p, beta)
                    rows.append(
                        dict(
                            method=method,
                            seed=seed,
                            mix=mix,
                            beta=beta,
                            cut=c,
                            **metrics(y, p, c),
                        )
                    )
            print(method, seed, flush=True)
    v = pd.DataFrame(rows)
    v["objective"] = (v.f1 + v.balanced) / 2
    v.to_csv(OUT / "validation.csv", index=False, mode="x")
    pd.DataFrame(costs).to_csv(OUT / "costs.csv", index=False, mode="x")
    selected = []
    for method, g in v.groupby("method"):
        q = g.groupby(["mix", "beta"]).mean(numeric_only=True)
        i = q.objective.idxmax()
        for arm, (mix, beta) in [("baseline", (0, 1)), ("candidate", i)]:
            selected.append(g[(g.mix == mix) & (g.beta == beta)].assign(arm=arm))
    picks = pd.concat(selected)
    picks.to_csv(OUT / "locked.csv", index=False, mode="x")
    return picks, models


def evaluate(picks, models):
    rows = []
    detail = []
    curves = []
    for pop in [None, *FRESH]:
        xs = {"profile": [], "sequence": []}
        events = []
        for name, f in frames(pop):
            t = f.date >= TEST
            for kind, blocks in xs.items():
                blocks.append(vectors(f, kind)[t])
            events.append(f.assign(first=onset(f)).loc[t])
        events = pd.concat(events, ignore_index=True)
        y = events.label.to_numpy(int)
        for g in picks.itertuples():
            info = {
                "population": pop or 0,
                "method": g.method,
                "seed": g.seed,
                "arm": g.arm,
            }
            start = perf_counter()
            p = sum(
                w
                * np.mean(
                    [
                        np.concatenate([tree(r).inplace_predict(x) for x in xs[k]])
                        for r in models[g.method, g.seed][k]
                    ],
                    axis=0,
                )
                for w, k in [(1 - g.mix, "profile"), (g.mix, "sequence")]
                if w
            )
            elapsed = (perf_counter() - start) * 1000
            m = metrics(y, p, g.cut)
            a = p >= g.cut
            rows.append(
                dict(
                    **info,
                    **m,
                    infer_ms=elapsed,
                    first_n=events["first"].sum(),
                    first_tp=a[events["first"]].sum(),
                )
            )
            if not pop:
                if g.arm == "baseline":
                    old = pd.read_csv("results/20_investigation/detection.csv")
                    z = old[(old.method == g.method) & (old.seed == g.seed)].iloc[0]
                    assert all(m[k] == z[k] for k in ["tn", "fp", "fn", "tp"]), (m, z)
                for site, idx in events.groupby("department").groups.items():
                    detail.append(
                        dict(**info, department=site, **metrics(y[idx], p[idx], g.cut))
                    )
                precision, rec, _ = precision_recall_curve(y, p, drop_intermediate=True)
                fp, tp, _ = roc_curve(y, p)
                for typ, u, v in [("PR", rec, precision), ("ROC", fp, tp)]:
                    curves.extend(
                        dict(**info, curve=typ, x=x, y=z) for x, z in zip(u, v)
                    )
    for name, data in [("runs", rows), ("departments", detail), ("curves", curves)]:
        pd.DataFrame(data).to_csv(OUT / (name + ".csv"), index=False, mode="x")


if __name__ == "__main__":
    evaluate(*fit())
