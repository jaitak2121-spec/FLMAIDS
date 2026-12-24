"""Validate historical locks on validation only. One replay per seed and policy."""

import random

import numpy as np
import pandas as pd

from src.security.target import pick
from src.team.final import OUT, PUBLIC, transport
from src.team.models import C, R, load, metrics, threshold
from src.team.service import proxy, serve, trace


def replay(budget, seeds):
    f, tr, v, t, xs = load()
    if budget == 900:
        missing = [
            i
            for i in seeds
            if not (R / str(i) / "Blend.npz").exists()
            and not (OUT / f"900-{i}.npy").exists()
        ]
        if missing:
            transport(f, tr, xs, missing, 900)
    del xs
    states = proxy(f)[-t.sum() :]
    users = f.user[t].tolist()
    days = f.date[t].map(lambda a: a.toordinal()).tolist()
    s = f.scenario.to_numpy()[t]
    y = (s > 0).astype(int)
    val = f.scenario.to_numpy()[v] > 0
    lock = pd.read_csv(
        "docs/security/target_validation.csv", float_precision="round_trip"
    )
    rows = []
    access = []
    for seed in seeds:
        name, beta = ("base", 1) if budget == 120 else ("blend", 2)
        r = lock[
            (lock.seed == seed)
            & (lock.name == name)
            & (lock.alpha == 0.75)
            & (lock.beta == beta)
        ].iloc[0]
        file = OUT / f"{budget}-{seed}.npy"
        p = (
            np.load(file)
            if file.exists()
            else np.load(R / str(seed) / "Blend.npz")["p"]
        )
        a, b = np.split(p, [v.sum()])
        assert r.raw == threshold(val, a)
        assert r.cut == pick(val, trace(f.user[v], a, r.raw, r.alpha), beta)
        risk = trace(users, b, r.raw, r.alpha)
        m = metrics(y, risk, r.cut, s)
        if budget == 900:
            old = (
                pd.read_csv("docs/security/target_test.csv")
                .query("seed==@seed")
                .iloc[0]
            )
            for k in ("tp", "fp", "fn", "tn"):
                assert old[k] == m[k]
        rows.append(dict(seed=seed, trees=budget, raw=r.raw, cut=r.cut, beta=beta, **m))
        policies = ["E5", "E6", "static"]
        random.Random(seed).shuffle(policies)
        pairs = []
        for policy in policies:
            result = serve(policy, b, users, days, states, r, y, s)
            if policy != "static":
                assert (result["fp"], result["tp"]) == (m["fp"], m["tp"])
                pairs.append(
                    [
                        result[k]
                        for k in [
                            "tier1",
                            "tier2",
                            "tier3",
                            "tier4",
                            "challenges",
                            "benign_challenges",
                        ]
                    ]
                )
            access.append(
                dict(
                    trees=budget,
                    **{
                        k: result[k]
                        for k in [
                            "seed",
                            "policy",
                            "mean_us",
                            "enforcement_us",
                            "fp",
                            "tp",
                            "fn",
                            "challenges",
                            "benign_challenges",
                            "tier1",
                            "tier2",
                            "tier3",
                            "tier4",
                        ]
                    },
                )
            )
        assert pairs[0] == pairs[1]
        print("Access checked", budget, seed, flush=True)
    return pd.DataFrame(rows), pd.DataFrame(access)


if __name__ == "__main__":
    seeds = pd.read_csv(OUT / "runs120.csv").groupby("seed").size()
    assert seeds.eq(7).all()
    model, access = zip(replay(120, seeds.index.tolist()), replay(900, C["seeds"]))
    pd.concat(model).to_csv(PUBLIC / "model_seeds.csv", index=False)
    pd.concat(access).to_csv(PUBLIC / "access_seeds.csv", index=False)
