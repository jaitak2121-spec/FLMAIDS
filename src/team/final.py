"""Matched final study. Run from repository root, without -O."""

import multiprocessing as mp
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import psutil

from src.security.experiment import Monitor, coordinator, generate, trial
from src.team.models import BAG, CONFIGS, PLUS, R, config, load, sites
from src.unified.daily import key_events
from src.validation.bench import SEEDS

OUT = Path("results/final")
PUBLIC = Path("docs/final")
ARMS = {"plain": "S0", "classical": "S2", "lattice": "S4", "A": "H1", "B": "H1"}


def audit(f, tr, v, t, xs):
    assert [int(f.scenario[m].gt(0).sum()) for m in (tr, v, t)] == [565, 157, 244]
    assert np.all(tr.astype(int) + v + t == 1)
    expected = {
        (actor, date[:10]): scenario
        for _, date, actor, owner, scenario in key_events().values()
        if actor == owner
    }
    actual = {
        (r.user, r.date.strftime("%m/%d/%Y")): r.scenario
        for r in f[f.scenario > 0].itertuples()
    }
    assert actual == expected
    assert all(np.isfinite(x).all() for x in xs)
    from src.security.target import matrix, metadata

    # Compare all pre-test rows to reconstruction without future days or labels.
    early = f.loc[~t].drop(columns="scenario")
    z = matrix(early)
    for original, partial in zip(xs, [z[:, :48], z, metadata(early, z)], strict=True):
        np.testing.assert_array_equal(original[~t], partial)


def transport(f, tr, xs, seeds, budget):
    y = f.scenario.gt(0).to_numpy(dtype="int32")
    members = [BAG] if budget == 120 else [BAG, *CONFIGS, *PLUS]
    path = OUT / f"runs{budget}.csv"
    rows = pd.read_csv(path).to_dict("records") if path.exists() else []
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(5) as pool:
        root = Path(folder)
        generate(root, 5)
        ctx = mp.get_context("spawn")
        parent, child = ctx.Pipe()
        server = ctx.Process(target=coordinator, args=(child, root), daemon=True)
        server.start()
        child.close()
        monitor = Monitor(server.pid)
        warm = False
        try:
            for seed in seeds:
                ids = sites(f, tr, seed)
                order = [(a, False) for a in ARMS] + [("A", True), ("B", True)]
                random.Random(seed).shuffle(order)
                for arm, resume in order:
                    if any(
                        r["seed"] == seed and r["arm"] == arm and r["resume"] == resume
                        for r in rows
                    ):
                        continue
                    stats = []
                    predictions = []
                    idle_check = psutil.cpu_percent(interval=0.5)
                    for _ in range(300):
                        if idle_check <= 25:
                            break
                        idle_check = psutil.cpu_percent(interval=0.5)
                    if idle_check > 25:
                        raise RuntimeError(f"Host busy {idle_check}%")
                    psutil.cpu_percent()
                    for name in members:
                        x = xs[2 if name in PLUS else 1 if name in CONFIGS else 0]
                        cfg = config(name, y[tr])
                        rounds = cfg["trees"] // 5
                        shards = [(x[i], y[i]) for i in ids]
                        args = (pool, parent, root, shards, [{}] * 5, seed)
                        if not warm:
                            trial(
                                *args, "H1", True, 2, monitor, resume=True, config=cfg
                            )
                            warm = True
                        row, m = trial(
                            *args,
                            ARMS[arm],
                            resume,
                            rounds,
                            monitor,
                            resume=resume,
                            config=cfg,
                        )
                        assert row["resumed_n"] == (5 * (rounds - 1) if resume else 0)
                        assert row["full_n"] == (0 if arm == "plain" else 5)
                        ref = OUT / f"{seed}-{name}.ubj"
                        data = m.save_raw(raw_format="ubj")
                        if not ref.exists():
                            ref.write_bytes(data)
                        assert data == ref.read_bytes()
                        p = m.inplace_predict(x[~tr])
                        if (R / str(seed) / (name + ".npz")).exists():
                            np.testing.assert_array_equal(
                                p, np.load(R / str(seed) / (name + ".npz"))["p"]
                            )
                        predictions.append(p)
                        stats.append(row)
                    result = np.mean(predictions, axis=0)
                    cache = OUT / f"{budget}-{seed}.npy"
                    if not cache.exists():
                        np.save(cache, result)
                    np.testing.assert_array_equal(result, np.load(cache))
                    record = {
                        "seed": seed,
                        "trees": budget,
                        "arm": arm,
                        "resume": resume,
                        "identical": True,
                        "pre_busy_pct": idle_check,
                        "host_busy_pct": psutil.cpu_percent(),
                    }
                    for key in [
                        "seconds",
                        "model_bytes",
                        "payload_bytes",
                        "wire_bytes",
                        "full_n",
                        "resumed_n",
                        "write_ns",
                        "read_ns",
                    ]:
                        record[key] = sum(a[key] for a in stats)
                    for kind in ["full", "resumed"]:
                        n = record[kind + "_n"]
                        record[kind + "_ms"] = (
                            sum(a[kind + "_ms"] * a[kind + "_n"] for a in stats) / n
                            if n
                            else None
                        )
                    rows.append(record)
                    pd.DataFrame(rows).to_csv(path, index=False)
                    print(budget, seed, arm, resume, record["seconds"], flush=True)
        finally:
            monitor.stop.set()
            if server.is_alive():
                parent.send(None)
            server.join(5)


if __name__ == "__main__":
    import sys

    if not __debug__:
        raise RuntimeError("Assertions required")
    OUT.mkdir(exist_ok=True)
    f, tr, v, t, xs = load()
    audit(f, tr, v, t, xs)
    print("Audit passed", flush=True)
    if sys.argv[1] == "run":
        transport(f, tr, xs, SEEDS, 120)
