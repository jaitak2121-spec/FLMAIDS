"""Matched delivery of the locked six-ensemble detector, no new model selection."""

import hashlib
import multiprocessing as mp
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from src.paper.merge import merge_round
from src.paper.study import quiet
from src.security.experiment import Monitor, coordinator, generate, trial
from src.security.policy import trace
from src.security.target import SEEDS, pick, scores, threshold
from src.team.models import BAG, CONFIGS, PLUS, config, load, sites
from src.team.service import proxy, serve

DEST = Path("docs/blend")
CACHE = Path("results/blend")
NAMES = [BAG, *CONFIGS, *PLUS]
ARMS = ["A2", "A3", "B1", "B2"]


def check():
    ref = pd.read_csv("docs/security/target_test.csv").set_index("seed")
    v = pd.read_csv(
        "docs/security/target_validation.csv", converters={"raw": float, "cut": float}
    )
    chosen = v[v.chosen].set_index("seed")
    assert ref.index.tolist() == chosen.index.tolist() == SEEDS
    assert (
        chosen.name.eq("blend").all()
        and chosen.alpha.eq(0.75).all()
        and chosen.beta.eq(2).all()
    )
    return ref, chosen


def run():
    CACHE.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
    ref, lock = check()
    f, tr, v, t, xs = load()
    y = f.scenario.gt(0).to_numpy("int32")
    log = CACHE / "runs.csv"
    rows = pd.read_csv(log).to_dict("records") if log.exists() else []
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(5) as pool:
        root = Path(tmp)
        generate(root, 5)
        ctx = mp.get_context("spawn")
        parent, child = ctx.Pipe()
        server = ctx.Process(
            target=coordinator, args=(child, root, merge_round), daemon=True
        )
        server.start()
        child.close()
        monitor = Monitor(server.pid)
        warm = False
        try:
            for seed in SEEDS:
                ids = sites(f, tr, seed)
                p = np.mean(
                    [
                        scores(k, seed, xs[2 if k in PLUS else 1][~tr])
                        for k in ["base", *CONFIGS, *PLUS]
                    ],
                    axis=0,
                )
                val, expected = np.split(p, [v.sum()])
                r = lock.loc[seed]
                assert (
                    threshold(y[v], val) == r.raw
                    and pick(y[v], trace(f.user[v], val, r.raw, r.alpha), 2) == r.cut
                )
                pred = trace(f.user[t], expected, r.raw, r.alpha) >= r.cut
                assert (pred & y[t].astype(bool)).sum() == ref.loc[seed, "tp"] and (
                    pred & (y[t] == 0)
                ).sum() == ref.loc[seed, "fp"]
                np.save(CACHE / f"{seed}.npy", expected)
                order = ARMS.copy()
                random.Random(seed).shuffle(order)
                for arm in order:
                    if any(z["arm"] == arm and z["seed"] == seed for z in rows):
                        continue
                    items = []
                    hashes = []
                    resume = arm in ("A3", "B2")
                    pre = quiet()
                    for name in NAMES:
                        x = xs[2 if name in PLUS else 1 if name in CONFIGS else 0]
                        cfg = config(name, y[tr])
                        shards = [(x[i], y[i]) for i in ids]
                        args = pool, parent, root, shards, [{}] * 5, seed, "H1", resume
                        if not warm:
                            trial(*args, 2, monitor, resume=resume, config=cfg)
                            warm = True
                        rounds = cfg["trees"] // 5
                        row, model = trial(
                            *args, rounds, monitor, resume=resume, config=cfg
                        )
                        assert (
                            row["full_n"] == 5
                            and row["resumed_n"] == 5 * (rounds - 1) * resume
                        )
                        np.testing.assert_array_equal(
                            model.inplace_predict(x[~tr]),
                            scores("base" if name == BAG else name, seed, x[~tr]),
                        )
                        hashes.append(row["payload_hash"])
                        items.append(row)
                    digest = hashlib.sha256("".join(hashes).encode()).hexdigest()
                    assert all(a["digest"] == digest for a in rows if a["seed"] == seed)
                    out = {
                        "seed": seed,
                        "arm": arm,
                        "digest": digest,
                        "pre_cpu": pre,
                        "identical": True,
                    }
                    for k in [
                        "seconds",
                        "cpu_s",
                        "model_bytes",
                        "wire_bytes",
                        "payload_bytes",
                        "full_n",
                        "resumed_n",
                        "rounds",
                        "write_ns",
                        "read_ns",
                    ]:
                        out[k] = sum(a[k] for a in items)
                    assert out["rounds"] == 180
                    out["rss_mb"] = max(a["rss_mb"] for a in items)
                    out["full_ms"] = np.mean([a["full_ms"] for a in items])
                    out["resumed_ms"] = (
                        np.average(
                            [a["resumed_ms"] for a in items],
                            weights=[a["resumed_n"] for a in items],
                        )
                        if resume
                        else None
                    )
                    rows.append(out)
                    pd.DataFrame(rows).to_csv(log, index=False)
                    print(
                        seed,
                        arm,
                        round(out["seconds"], 2),
                        out["resumed_n"],
                        flush=True,
                    )
        finally:
            monitor.stop.set()
            if server.is_alive():
                parent.send(None)
            server.join(5)
    assert len(rows) == 40
    pd.DataFrame(rows).drop(columns="digest").to_csv(
        DEST / "transport.csv", index=False
    )


def access():
    ref, lock = check()
    f, _, _, test, _ = load()
    users = f.user[test].tolist()
    days = f.date[test].map(lambda value: value.toordinal()).tolist()
    states = proxy(f)[-test.sum() :]
    scenario = f.scenario.to_numpy()[test]
    y = (scenario > 0).astype(int)
    records = []
    for seed in SEEDS:
        p = np.load(CACHE / f"{seed}.npy")
        row = SimpleNamespace(seed=seed, **lock.loc[seed].to_dict())
        policies = ["E5", "E6"]
        random.Random(seed).shuffle(policies)
        previous = None
        for policy in policies:
            quiet()
            actions = []
            result = serve(
                policy, p, users, days, states, row, y, scenario, decisions=actions
            )
            assert all(result[k] == ref.loc[seed, k] for k in ("tp", "fp", "fn", "tn"))
            if previous is not None:
                assert actions == previous
            previous = actions
            records.append(
                {
                    k: result[k]
                    for k in (
                        "seed",
                        "policy",
                        "tp",
                        "fp",
                        "fn",
                        "benign_challenges",
                        "challenges",
                        "mean_us",
                        "median_us",
                        "p95_us",
                        "enforcement_us",
                        "tier1",
                        "tier2",
                        "tier3",
                        "tier4",
                    )
                }
            )
        print("Verified matched decisions", seed, flush=True)
    pd.DataFrame(records).to_csv(DEST / "access.csv", index=False)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["transport", "access"])
    if parser.parse_args().stage == "transport":
        run()
    else:
        access()
