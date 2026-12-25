"""Eight transport conditions against the immutable selected checkpoint."""

import multiprocessing as mp
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import psutil

from src.paper.evaluate import access, locked
from src.paper.merge import merge_round
from src.paper.study import SEEDS, H, P, R, features, quiet, sites, tree
from src.security.experiment import Monitor, coordinator, generate, trial
from src.security.micro import bench
from src.team.models import load


def components():
    rows = []
    for seed in SEEDS:
        b = tree((R / f"Selected_{seed}.ubj").read_bytes())
        update = bytes(b[:1].save_raw(raw_format="json"))
        for j in range(31):
            for method in ["AES-256-GCM", "ML-KEM-768", "ML-DSA-65", "X25519"]:
                result = bench(
                    method, j, update if method.startswith(("AES", "ML-DSA")) else b""
                )
                if j:
                    rows.append(dict(seed=seed, **result))
    pd.DataFrame(rows).to_csv(P / "components.csv", index=False)


def run():
    lock = locked()
    cfg = lock["selected"]
    rounds = cfg["trees"] // 5
    f, tr, _, t, xs = load()
    x = features(xs)[cfg["features"]]
    del xs
    y = f.scenario.gt(0).to_numpy("int32")
    file = R / "transport.csv"
    rows = pd.read_csv(file).to_dict("records") if file.exists() else []
    cfg = dict(cfg, sampling={"min_child_weight": cfg["min_child_weight"]})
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
                shards = [(x[i], y[i]) for i in sites(f, tr, seed)]
                expected = (R / f"Selected_{seed}.ubj").read_bytes()
                prediction = np.load(R / f"score_{seed}.npy")
                args = pool, parent, root, shards, [{}] * 5, seed
                order = list(H["arms"])
                random.Random(seed).shuffle(order)
                for arm in order:
                    if any(r["arm"] == arm and r["seed"] == seed for r in rows):
                        continue
                    profile = H["arms"][arm]
                    resume = arm in ("A3", "B2")
                    fresh = resume or arm == "A1"
                    if not warm:
                        trial(*args, "H1", True, 2, monitor, resume=True, config=cfg)
                        warm = True
                    pre = quiet()
                    row, model = trial(
                        *args,
                        profile,
                        fresh,
                        rounds,
                        monitor,
                        resume=resume,
                        config=cfg,
                    )
                    row["host_busy"] = psutil.cpu_percent()
                    assert row["full_n"] == (
                        0 if profile == "S0" else 5 * (rounds if arm == "A1" else 1)
                    )
                    assert row["resumed_n"] == (5 * (rounds - 1) if resume else 0)
                    assert model.save_raw(raw_format="ubj") == expected
                    np.testing.assert_array_equal(
                        prediction, model.inplace_predict(x[t])
                    )
                    row.update(
                        arm=arm,
                        pre_cpu=pre,
                        identical=True,
                        extra_bytes=row["wire_bytes"] - row["payload_bytes"],
                        write_ms=row.pop("write_ns") / 1e6 if arm != "S0" else None,
                        read_ms=row.pop("read_ns") / 1e6 if arm != "S0" else None,
                    )
                    row.pop("read_ns", None)
                    row.pop("write_ns", None)
                    if any(
                        r["seed"] == seed
                        and (
                            r["payload_bytes"] != row["payload_bytes"]
                            or r["payload_hash"] != row["payload_hash"]
                        )
                        for r in rows
                    ):
                        raise ValueError("Model payload mismatch")
                    rows.append(row)
                    pd.DataFrame(rows).to_csv(file, index=False)
                    print(seed, arm, round(row["seconds"], 3), flush=True)
        finally:
            monitor.stop.set()
            if server.is_alive():
                parent.send(None)
            server.join(5)
    z = pd.DataFrame(rows)
    assert len(z) == 80 and not z.duplicated(["seed", "arm"]).any()
    published = z.drop(columns="payload_hash").merge(
        pd.read_csv(P / "models.csv").query("window=='full' and name=='Selected'")[
            [
                "seed",
                "accuracy",
                "balanced",
                "precision",
                "recall",
                "f1",
                "pr_auc",
                "roc_auc",
                "fpr",
            ]
        ],
        on="seed",
        validate="m:1",
    )
    assert len(published) == 80
    published.to_csv(P / "transport.csv", index=False)


if __name__ == "__main__":
    run()
    components()
    access()
