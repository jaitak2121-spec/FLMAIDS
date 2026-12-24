"""Matched transport trials. No employee risk reaches the transport selector."""

import multiprocessing as mp
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from src.security.experiment import Monitor, coordinator, generate, trial
from src.team.models import BAG, CONFIGS, PLUS, C, D, R, config, load, sites


def choose():
    m = pd.read_csv(D / "models.csv")
    v = m.query(
        "score=='EWMA' and rule=='TNR97' and model in ['FedXgbBagging','Krish']"
    )[["model", "val_ap", "val_balanced"]]
    return (
        v.groupby("model")
        .mean()
        .sort_values(["val_ap", "val_balanced"], ascending=False)
        .index[0]
    )


def run(smoke=False):
    f, tr, _v, _t, xs = load()
    y = f.scenario.gt(0).to_numpy(dtype="int32")
    selected = BAG if smoke else choose()
    file = R / "smoke.csv" if smoke else D / "transport.csv"
    rows = pd.read_csv(file).to_dict("records") if file.exists() else []
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(5) as pool:
        root = Path(folder)
        generate(root, C["clients"])
        ctx = mp.get_context("spawn")
        parent, child = ctx.Pipe()
        server = ctx.Process(target=coordinator, args=(child, root), daemon=True)
        server.start()
        child.close()
        monitor = Monitor(server.pid)
        try:
            for seed in C["seeds"][: 1 if smoke else None]:
                ids = sites(f, tr, seed)
                order = ["E4"] if smoke else list(C["profiles"])
                random.Random(seed).shuffle(order)
                if not smoke:
                    order += ["Blend", "BlendPSK"]
                for arm in order:
                    if any(r["seed"] == seed and r["arm"] == arm for r in rows):
                        continue
                    profile = C["profiles"].get(arm, "H1")
                    fresh = arm in ["A1", "E4", "BlendPSK"]
                    resume = arm in ("E4", "BlendPSK")
                    items = []
                    preds = []
                    for name in (
                        [BAG, *CONFIGS, *PLUS]
                        if arm.startswith("Blend")
                        else [selected]
                    ):
                        x = xs[2 if name in PLUS else 1 if name in CONFIGS else 0]
                        shards = [(x[i], y[i]) for i in ids]
                        cfg = config(name, y[tr])
                        rounds = cfg["trees"] // len(ids)
                        args = (
                            pool,
                            parent,
                            root,
                            shards,
                            [{}] * len(ids),
                            seed,
                            profile,
                            fresh,
                        )
                        if seed == C["seeds"][0] and not arm.startswith("Blend"):
                            trial(*args, 2, monitor, resume=resume, config=cfg)
                        row, model = trial(
                            *args, rounds, monitor, resume=resume, config=cfg
                        )
                        assert row["resumed_n"] == (
                            len(ids) * (rounds - 1) if resume else 0
                        )
                        assert row["full_n"] == (
                            0
                            if profile == "S0"
                            else len(ids) * (rounds if arm == "A1" else 1)
                        )
                        p = model.inplace_predict(x[~tr])
                        np.testing.assert_array_equal(
                            p, np.load(R / str(seed) / (name + ".npz"))["p"]
                        )
                        preds.append(p)
                        items.append(row)
                    method = "Blend" if arm.startswith("Blend") else selected
                    delivered = np.mean(preds, axis=0)
                    np.testing.assert_array_equal(
                        delivered, np.load(R / str(seed) / (method + ".npz"))["p"]
                    )
                    np.save(R / str(seed) / (arm + "-delivered.npy"), delivered)
                    out = {
                        "seed": seed,
                        "arm": arm,
                        "model": method,
                        "profile": profile,
                        "identical": True,
                        "connections": row["connections"],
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
                        "aggregate_s",
                        "transfer_s",
                    ]:
                        out[k] = sum(a[k] for a in items)
                    out["cpu_pct"] = 100 * out["cpu_s"] / out["seconds"]
                    out["rss_mb"] = max(a["rss_mb"] for a in items)
                    for k in ["full_ms", "resumed_ms"]:
                        out[k] = (
                            np.average(
                                [a[k] for a in items],
                                weights=[a[k.replace("_ms", "_n")] for a in items],
                            )
                            if row[k] is not None
                            else None
                        )
                    rows.append(out)
                    pd.DataFrame(rows).to_csv(file, index=False)
                    print(seed, arm, out["seconds"], out["resumed_n"], flush=True)
        finally:
            monitor.stop.set()
            if server.is_alive():
                parent.send(None)
            server.join(5)


if __name__ == "__main__":
    import sys

    run("--smoke" in sys.argv)
