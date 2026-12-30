"""Balanced accuracy and alarm-limited Bagging, with validation locks before replay."""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import roc_curve

from src.application.core import BAG, SEEDS, Department, train, tree
from src.bulk.fit import check, onset
from src.departments.generate import FEATURES, TEST, VALID
from src.edition.study import choose, frames, metrics, vectors
from src.paper.blend import check as integrity
from src.security.policy import trace
from src.security.target import CONFIGS, PLUS, scores
from src.security.target import SEEDS as CERT
from src.team.models import load, threshold

OUT = Path(os.getenv("STUDY23", "results/23_bagging"))
NEW = [20320711, 20320712, 20320713]
# view, depth, positive weight, effective learning rate
SPEC = [
    ("profile", 3, 2, 0.08),
    ("profile", 5, 10, 0.08),
    ("sequence", 3, 2, 0.08),
    ("sequence", 5, 10, 0.08),
    ("context", 3, 5, 0.08),
    ("context", 5, 30, 0.06),
    ("context", 4, 100, 0.05),
    ("context", 4, 1, 0.1),
]


def context(f):
    # Estimate normal workload and channel shares from past active days only.
    user = f.user
    z = f[["file", "http", "email", "Connect", "Logon", "attachments"]].astype(float)
    z["late"] = f[FEATURES[5:10]].sum(axis=1)
    z["total"] = f[FEATURES[:5]].sum(axis=1)
    n = f.groupby("user").cumcount()
    prev = z.groupby(user).cumsum() - z
    m = prev.div(n.clip(lower=1), axis=0)
    main = ["file", "http", "email"]
    ratio = (z[main] + 2) / (m[main] + 2)
    scale = ratio.median(axis=1).clip(0.25, 4)
    e = m.mul(scale, axis=0)
    e["late"] = z.total * (m.late + 0.2) / (m.total + 1)
    e["attachments"] = z.email * (m.attachments + 0.2) / (m.email + 1)
    v = 2 * (np.sqrt(z + 0.375) - np.sqrt(e + 0.375))
    v.loc[n < 3] = 0
    out = v.copy()
    for a, b in [("file", "Connect"), ("http", "Logon"), ("email", "attachments")]:
        rest = [k for k in main if k != a]
        other = (z[rest].sum(axis=1) + 4) / (m[rest].sum(axis=1) + 4)
        residual = 2 * (np.sqrt(z[a] + 0.375) - np.sqrt(m[a] * other + 0.375))
        residual.loc[n < 3] = 0
        out[a + "_relative"] = residual
        strength = residual.clip(0, 12) + v[b].clip(0, 12) + v.late.clip(0, 12)
        out[a + "_current"] = strength
        history = strength.groupby(user).shift(fill_value=0)
        out[a + "_prior"] = history
        out[a + "_pair"] = strength * history
        out[a + "_run"] = np.minimum(strength, history)
        out[a + "_recent"] = history + history.groupby(user).shift(fill_value=0) * 0.5
    out["late_share"] = m.late / (m.total + 1)
    out["usb_rate"] = m.Connect
    out["usual_volume"] = m.total
    return out.to_numpy(dtype="f")


def features(f, key):
    safe = f[["user", "date", *FEATURES]]
    return context(safe) if key == "context" else vectors(safe, key)


def rule(y, p, limit):
    f, r, c = roc_curve(y, p, drop_intermediate=False)
    ok = (f <= limit) & np.isfinite(c)
    return float(c[np.argmax(np.where(ok, r - f, -np.inf))])


def write(frame, name):
    frame.to_csv(OUT / (name + ".csv"), index=False, mode="x")


def select(kind, allv):
    rows = []
    for seed, (y, d, base) in allv.items():
        cap = metrics(y, d["original"], base)["fpr"]
        for name, p in d.items():
            for arm, cut in [
                ("balanced", rule(y, p, 1)),
                ("limited", rule(y, p, cap)),
                ("F1", choose(y, p, 1)),
            ]:
                rows.append(
                    dict(
                        seed=seed, variant=name, arm=arm, cut=cut, **metrics(y, p, cut)
                    )
                )
        rows.append(
            dict(
                seed=seed,
                variant="original",
                arm="original",
                cut=base,
                **metrics(y, d["original"], base),
            )
        )
    v = pd.DataFrame(rows)
    write(v, kind + "_validation")
    picks = []
    for arm, g in v.groupby("arm"):
        q = g.groupby("variant", sort=False)[["balanced", "f1"]].mean()
        name = q.sort_values(
            ["f1", "balanced"] if arm == "F1" else ["balanced", "f1"], ascending=False
        ).index[0]
        picks.append(g[g.variant == name])
    locked = pd.concat(picks)
    write(locked, kind + "_locked")
    print(
        kind,
        locked.groupby(["arm", "variant"])[["balanced", "f1", "fpr"]].mean(),
        flush=True,
    )
    return locked


def cert():
    ref, lock = integrity()
    f, _, v, t, x = load()
    y = f.scenario.gt(0).to_numpy("i")

    def pool(seed, mask):
        pp = np.stack(
            [
                scores(k, seed, x[2 if k in PLUS else 1][mask])
                for k in ["base", *CONFIGS, *PLUS]
            ]
        )
        return {
            "mean": pp.mean(0),
            "trim": np.sort(pp, axis=0)[1:-1].mean(0),
            "metadata": 0.5 * pp.mean(0) + 0.5 * pp[-2:].mean(0),
        }

    def risks(seed, mask):
        ps = pool(seed, mask)
        if mask is t:
            np.testing.assert_array_equal(
                ps["mean"], np.load(f"results/blend/{seed}.npy")
            )
        d = {}
        for name, p in ps.items():
            raw = cuts[seed, name] if mask is t else threshold(y[v], p)
            cuts[seed, name] = raw
            for alpha in [0.75, 1, 0.5, 0.25]:
                key = (
                    "original"
                    if name == "mean" and alpha == 0.75
                    else name + str(alpha)
                )
                d[key] = trace(f.user[mask], p, raw, alpha)
        return d

    cuts = {}
    val = {s: (y[v], risks(s, v), lock.loc[s, "cut"]) for s in CERT}
    picks = select("cert", val)
    write(
        pd.DataFrame(
            [(s, k, c) for (s, k), c in cuts.items()],
            columns=["seed", "pool", "anchor"],
        ),
        "anchors",
    )
    out = []
    for s in CERT:
        d = risks(s, t)
        for a in picks[picks.seed == s].itertuples():
            m = metrics(y[t], d[a.variant], a.cut)
            if a.arm == "original":
                assert all(m[k] == ref.loc[s, k] for k in ["tn", "fp", "fn", "tp"])
            out.append(dict(dataset="CERT", population=0, seed=s, arm=a.arm, **m))
    write(pd.DataFrame(out), "cert_runs")


def blends(p):
    base = np.mean(p[:2], axis=0)
    seq = np.mean(p[2:4], axis=0)
    ctx = np.mean(p[4:], axis=0)
    return {
        "original": base,
        "sequence": seq,
        "context": ctx,
        "light": (p[4] + p[7]) / 2,
        "weighted": (p[5] + p[6]) / 2,
        "all": np.mean(p, axis=0),
        "hybrid": (seq + ctx) / 2,
        "previous": 0.25 * base + 0.75 * seq,
    }


def predict(models, x):
    return blends(
        [
            np.concatenate([tree(raw).inplace_predict(a) for a in x[spec[0]]])
            for raw, spec in zip(models, SPEC, strict=True)
        ]
    )


def synthetic():
    check()
    nodes = {k: [] for k in ["profile", "sequence", "context"]}
    xv = {k: [] for k in nodes}
    y = []
    for name, f in frames():
        f = f[f.date < TEST]
        t = f.date < VALID
        y.extend(f.label[~t])
        for k, collection in nodes.items():
            x = features(f, k)
            np.testing.assert_array_equal(x[t], features(f[t], k))
            node = Department.__new__(Department)
            node.name = name
            node.data = xgb.DMatrix(x[t], label=f.label[t], nthread=1)
            collection.append(node)
            xv[k].append(x[~t])
    y = np.array(y)
    val, models, cost = {}, {}, []
    for s in SEEDS:
        models[s] = []
        for i, (k, depth, w, eta) in enumerate(SPEC):
            raw, m = train(
                nodes[k], BAG, i, s, settings=("equal", depth, w, 5 * eta, 1)
            )
            models[s].append(raw)
            cost.append(
                dict(seed=s, index=i, view=k, depth=depth, weight=w, eta=eta, **m)
            )
        d = predict(models[s], xv)
        val[s] = (y, d, choose(y, d["original"], 1))
        print("fit", s, flush=True)
    write(pd.DataFrame(cost), "components")
    picks = select("synthetic", val)
    old = (
        pd.read_csv("results/22_edition/runs.csv")
        .query("population==0 and method=='FedXgbBagging' and arm=='baseline'")
        .set_index("seed")
    )
    out, local = [], []
    for pop in [0, *NEW]:
        xt = {k: [] for k in nodes}
        parts = []
        for name, f in frames(pop):
            t = f.date >= TEST
            for k in nodes:
                xt[k].append(features(f, k)[t])
            parts.append(f.assign(first=onset(f))[t])
        events = pd.concat(parts, ignore_index=True)
        y = events.label.to_numpy(int)
        for s in SEEDS:
            d = predict(models[s], xt)
            for a in picks[picks.seed == s].itertuples():
                p = d[a.variant]
                m = metrics(y, p, a.cut)
                if not pop and a.arm == "original":
                    assert all(m[k] == old.loc[s, k] for k in ["tn", "fp", "fn", "tp"])
                info = {
                    "dataset": "Transfer" if pop else "Synthetic",
                    "population": pop,
                    "seed": s,
                    "arm": a.arm,
                }
                out.append(
                    dict(
                        **info,
                        **m,
                        first_tp=((p >= a.cut) & events["first"]).sum(),
                        first_n=events["first"].sum(),
                    )
                )
                for site, idx in events.groupby("department").groups.items():
                    local.append(
                        dict(**info, department=site, **metrics(y[idx], p[idx], a.cut))
                    )
        print("checked", pop, flush=True)
    write(pd.DataFrame(out), "synthetic_runs")
    write(pd.DataFrame(local), "departments")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    synthetic()
    cert()
