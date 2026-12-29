"""Score frozen checkpoints. Only the reporting code sees latent diagnostics."""

import json
from hashlib import sha256

import numpy as np
import pandas as pd

from src.bulk.fit import (
    ARMS,
    FEATURES,
    FRESH,
    OUT,
    PREV,
    PROFILES,
    SEEDS,
    TEST,
    check,
    onset,
    predict,
    xview,
)
from src.bulk.select import load
from src.departments.benchmark import counts
from src.departments.generate import ROOT, simulate


def data(population, kinds):
    inputs = {kind: [] for kind in kinds}
    events = []
    for site in PROFILES:
        f = simulate(site, population)
        idx = f.date.ge(TEST)
        for kind in kinds:
            inputs[kind].append(xview(f, kind)[idx])
        # Only for post-hoc error attribution. Match the generator stream exactly.
        stream = np.random.SeedSequence([population, list(PROFILES).index(site)]).spawn(
            3
        )[2]
        rng = np.random.default_rng(stream)
        activity = rng.choice([0, 1, 2, 3], len(f), p=[0.972, 0.010, 0.010, 0.008])
        level = rng.lognormal(-0.1, 0.55, len(f))
        f["first"] = onset(f)
        f["family"] = np.where(f.label.eq(1), f.scenario, activity)
        f["bulk"] = f.label.eq(0) & (activity > 0)
        f["low"] = f.label.eq(1) & (level < np.exp(-0.1))
        f["off_share"] = f[FEATURES[5:10]].sum(axis=1) / f[FEATURES[:5]].sum(axis=1)
        events.append(f.loc[idx])
    return inputs, pd.concat(events, ignore_index=True)


def analyze(g):
    y = g.label.to_numpy()
    a = g.alert
    first = g["first"]
    cont = g.label.eq(1) & ~first
    bulk = g.bulk
    return dict(
        first_n=first.sum(),
        first_tp=a[first].sum(),
        first_recall=a[first].mean(),
        continued_n=cont.sum(),
        continued_tp=a[cont].sum(),
        continued_recall=a[cont].mean(),
        bulk_n=bulk.sum(),
        bulk_fp=a[bulk].sum(),
        ordinary_fp=a[g.label.eq(0) & ~bulk].sum(),
        bulk_fpr=a[bulk].mean(),
        **counts(y, g.score.to_numpy(), g.cut.iloc[0]),
    )


def detail(f, key):
    masks = {
        "First detected": f["first"] & f.alert,
        "First missed": f["first"] & ~f.alert,
        "Continued": f.label.eq(1) & ~f["first"],
        "Bulk alerted": f.bulk & f.alert,
        "Bulk clear": f.bulk & ~f.alert,
        "Other benign": f.label.eq(0) & ~f.bulk,
    }
    rows = []
    for stage, mask in masks.items():
        for family, name in enumerate(["Ordinary", "File", "Mail", "Admin"]):
            g = f[mask & f.family.eq(family)]
            if len(g):
                cols = [
                    "file",
                    "Connect",
                    "email",
                    "attachments",
                    "http",
                    "Logon",
                    "off_share",
                    "score",
                ]
                rows.append(
                    dict(
                        **key,
                        stage=stage,
                        family=name,
                        n=len(g),
                        alerts=g.alert.sum(),
                        below_median=g.low.sum(),
                        **g[cols].median().to_dict(),
                    )
                )
    return rows


def run():
    check()
    lock = json.loads((OUT / "lock.json").read_text())
    assert (
        lock["arms"] == json.loads(json.dumps(ARMS))
        and FRESH == lock["fresh"]
        and SEEDS == lock["seeds"]
    )
    assert (
        sha256((OUT / "validation.csv").read_bytes()).hexdigest() == lock["validation"]
    )
    validation = pd.read_csv(OUT / "validation.csv", float_precision="round_trip")
    old = (
        pd.read_csv(PREV / "detection.csv", float_precision="round_trip")
        .query("method=='FedXgbBagging'")
        .set_index("seed")
    )
    tests = []
    sites = []
    errors = []
    changes = []
    choices = {
        ("Original", "F1"),
        ("Combined", "F1"),
        ("Compact", "F1"),
        tuple(lock["selected"]),
    }
    for pop in [ROOT, *FRESH]:
        inp, f = data(
            pop,
            {
                spec[0]
                for arm, spec in ARMS.items()
                if pop == ROOT or any(a == arm for a, b in choices)
            },
        )
        cached = {}
        for arm, spec in ARMS.items():
            for seed in SEEDS:
                v = validation[(validation.arm == arm) & (validation.seed == seed)]
                if pop != ROOT:
                    v = v[v.rule.map(lambda r, arm=arm: (arm, r) in choices)]
                if v.empty:
                    continue
                models = load(arm, seed)[0]
                assert sha256(b"".join(models)).hexdigest() == v.digest.iloc[0]
                p = predict(models, inp[spec[0]])
                h = sha256(p.tobytes()).hexdigest()
                for r in v.itertuples():
                    key = {"population": pop, "arm": arm, "rule": r.rule, "seed": seed}
                    f["cut"] = r.cut
                    f["score"] = p
                    f["alert"] = p >= r.cut
                    m = analyze(f)
                    if (arm, r.rule) == ("Original", "F1"):
                        cached[seed] = f.alert.copy()
                        if pop == ROOT:
                            a = old.loc[seed]
                            assert h == a.prediction_digest and r.cut == a.cut
                            for col in (
                                "tn",
                                "fp",
                                "fn",
                                "tp",
                                "balanced_accuracy",
                                "precision",
                                "recall",
                                "f1",
                            ):
                                assert np.isclose(a[col], m[col])
                            if seed == 17:
                                assert (
                                    m["first_tp"],
                                    m["first_n"],
                                    m["bulk_fp"],
                                    m["fp"],
                                ) == (17, 61, 34, 35)
                    tests.append(dict(**key, cut=r.cut, prediction_digest=h, **m))
                    for site, g in f.groupby("department"):
                        sites.append(dict(**key, site=site, **analyze(g)))
                    if pop == ROOT:
                        errors.extend(detail(f, key))
                    for category, idx in [
                        ("First", f["first"]),
                        ("Continued", f.label.eq(1) & ~f["first"]),
                        ("Bulk", f.bulk),
                        ("Ordinary", f.label.eq(0) & ~f.bulk),
                    ]:
                        before = cached[seed][idx]
                        after = f.alert[idx]
                        changes.append(
                            dict(
                                **key,
                                category=category,
                                n=idx.sum(),
                                both=(before & after).sum(),
                                added=(~before & after).sum(),
                                removed=(before & ~after).sum(),
                                neither=(~before & ~after).sum(),
                            )
                        )
        print(pop, "scored", flush=True)
    for name, rows in [
        ("scores", tests),
        ("clients", sites),
        ("diagnosis", errors),
        ("transitions", changes),
    ]:
        pd.DataFrame(rows).to_csv(OUT / (name + ".csv"), index=False, mode="x")


if __name__ == "__main__":
    run()
