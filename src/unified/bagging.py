"""Parallel FedXgbBagging follow-up. Search uses training and validation only."""

import os

os.environ["OMP_NUM_THREADS"] = "1"

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, get_ident
from time import perf_counter

import numpy as np
import pandas as pd
from flwr.app import ConfigRecord, Message, MetricRecord, RecordDict
from flwr.supercore.task_identity import TaskIdentity
from sklearn.metrics import average_precision_score

from src.federated.fedxgb_cyclic.client import decode, encode
from src.federated.simulation import LocalGrid
from src.models.train import tree
from src.unified.daily import FEATURES
from src.unified.learning import boost, get_strategy
from src.unified.run import FRAME, ROOT, threshold
from src.unified.split import Shard, fingerprint

OUT = Path("results/parallel_bagging")
MODES = ["iid", "department"]
SEEDS = [17, 29, 43]
# Nominal shrinkage (divided by five locally), depth, positive weight.
GRID = [
    (0.2, 3, 1),
    (0.4, 3, 5),
    (0.4, 5, 1),
    (0.4, 5, 5),
    (0.3, 5, 20),
    (0.3, 7, 5),
    (0.4, 5, 5),
    (0.3, 5, 20),
]
CONTEXT = 6
BUDGETS = [40, 80, 120]
NODES = list(range(1, 6))


def partition(seed, mode):
    return ROOT / "partitions" / f"{seed}-{mode}"


def worker(shard, node, raw, c, gate):
    x, y = shard.load(node)
    gate.wait(timeout=60)
    start = perf_counter()
    update = boost(raw, x, y, c)
    return update, len(x), get_ident(), start, perf_counter()


def parallel(pool, msgs, shards, c):
    ids = [m.metadata.dst_node_id for m in msgs]
    assert ids == NODES
    raws = [decode(m.content["arrays"]) for m in msgs]
    assert all(r == raws[0] for r in raws)
    gate = Barrier(5)
    tasks = [
        pool.submit(worker, shards[node], node, raw, c, gate)
        for node, raw in zip(ids, raws)
    ]
    done = [job.result() for job in tasks]
    assert len({r[2] for r in done}) == 5
    overlap = min(r[4] for r in done) - max(r[3] for r in done)
    replies = []
    for m, (update, n, *_) in zip(msgs, done):
        assert tree(update).num_boosted_rounds() == 1
        content = RecordDict(
            {
                "arrays": encode(update),
                "metrics": MetricRecord({"num-examples": n, "steps": 1}),
            }
        )
        replies.append(Message(content=content, reply_to=m))
    return replies, overlap


def context_features(frame):
    """Strictly earlier active days of the same account. No label inputs."""
    assert (
        frame.date.is_monotonic_increasing
        and not frame.duplicated(["user", "date"]).any()
    )
    x = np.log1p(frame[FEATURES].astype(float))
    users = frame.user
    count = frame.groupby("user").cumcount()
    total = x.groupby(users).cumsum() - x
    prior = total.div(count.clip(lower=1), axis=0)
    recent = (total - total.groupby(users).shift(7, fill_value=0)).div(
        count.clip(1, 7), axis=0
    )
    return np.column_stack([x - prior, recent]).astype("float32")


def context(test=False):
    f = pd.read_parquet(
        FRAME,
        columns=["date", "user", *FEATURES],
        filters=None if test else [("date", "<", pd.Timestamp("2011-01-01"))],
    )
    return context_features(f)


def augment(path, x, extra):
    with np.load(path) as data:
        return np.column_stack([x, extra[data["idx"]]])


def fit(pool, seed, mode, index, extra=None):
    rate, depth, weight = GRID[index]
    base = partition(seed, mode)
    manifest = json.loads((base / "manifest.json").read_text())
    shards = {}
    for node in NODES:
        meta = manifest["shards"][str(node)]
        shards[node] = Shard(node, base / f"{node}.npz", meta["sha256"], meta["rows"])
    if extra is not None:
        dest = OUT / "shards" / mode / str(seed)
        dest.mkdir(exist_ok=True, parents=True)
        for node, shard in shards.items():
            local_x, local_y = shard.load(node)
            filename = dest / f"{node}.npz"
            np.savez(filename, x=augment(shard.path, local_x, extra), y=local_y)
            shards[node] = Shard(node, filename, fingerprint(filename), len(local_y))
    folder = OUT / mode / str(seed) / str(index)
    folder.mkdir(parents=True, exist_ok=True)
    with np.load(base / "val.npz") as z:
        x, y = z["x"], z["y"]
    if extra is not None:
        x = augment(base / "val.npz", x, extra)
    c = {
        "method": "FedXgbBagging",
        "clients": 5,
        "rate": rate,
        "depth": depth,
        "weight": weight,
        "seed": seed,
    }
    TaskIdentity.run_id, TaskIdentity.node_id, TaskIdentity.task_id = seed, 0, 1
    strategy = get_strategy(c)
    grid = LocalGrid(5)
    params = encode(b"")
    volume = seconds = 0
    rows = []
    for r in range(1, 1 + (8 if index == 0 else max(BUDGETS) // 5)):
        start = perf_counter()
        msgs = sorted(
            strategy.configure_train(r, params, ConfigRecord(), grid),
            key=lambda m: m.metadata.dst_node_id,
        )
        replies, overlap = parallel(pool, msgs, shards, c)
        volume += sum(m.content["arrays"].count_bytes() for m in msgs + replies)
        params = strategy.aggregate_train(r, replies)[0]
        model = tree(decode(params))
        assert model.num_boosted_rounds() == 5 * r
        seconds += perf_counter() - start
        p = model.inplace_predict(x)
        row = {
            "mode": mode,
            "seed": seed,
            "candidate": index,
            "rate": rate,
            "depth": depth,
            "weight": weight,
            "trees": r * 5,
            "seconds": seconds,
            "bytes": volume,
            "overlap": overlap,
            "val_ap": average_precision_score(y, p),
        }
        if r * 5 in BUDGETS:
            name = folder / f"{5 * r}.ubj"
            model.save_model(name)
            row["model_bytes"] = name.stat().st_size
            cut = threshold(y, p)
            tp = int(y[p >= cut].sum())
            row.update(
                threshold=cut,
                val_f1=2 * tp / (y.sum() + (p >= cut).sum()),
                val_recall=tp / y.sum(),
            )
            if index == 0:
                old = ROOT / str(seed) / mode / c["method"] / "0.2" / "final.ubj"
                np.testing.assert_array_equal(
                    tree(old.read_bytes()).inplace_predict(x), p
                )
        rows.append(row)
    pd.DataFrame(rows).to_csv(folder / "log.csv", index=False)
    print(
        mode, seed, index, round(rows[-1]["val_ap"], 3), round(seconds, 2), flush=True
    )
    return rows


def search(resume=False):
    extra = None
    rows = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        for i in range(len(GRID)):
            if i == CONTEXT:
                extra = context()
            for mode in MODES:
                for seed in SEEDS:
                    if resume and i < CONTEXT:
                        rows.extend(
                            pd.read_csv(
                                OUT / mode / str(seed) / str(i) / "log.csv",
                                converters={
                                    "threshold": lambda v: float(v) if v else np.nan
                                },
                            ).to_dict("records")
                        )
                    else:
                        rows.extend(fit(pool, seed, mode, i, extra))
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "history.csv", index=False)
    lock(df)


def lock(df):
    scores = (
        df.dropna(subset=["threshold"])
        .groupby(["trees", "candidate"])[["val_f1", "val_recall", "val_ap"]]
        .mean()
    )
    print(scores)
    choices = {}
    for label, allowed in [
        ("matched", [40]),
        ("expanded", [80, 120]),
        ("history40", [40]),
        ("history", [80, 120]),
    ]:
        group = scores.loc[scores.index.get_level_values("trees").isin(allowed)]
        group = group[
            (group.index.get_level_values("candidate") >= CONTEXT)
            == label.startswith("history")
        ]
        trees, index = group.sort_values(
            ["val_f1", "val_recall", "val_ap"], ascending=False
        ).index[0]
        choices[label] = df[(df.trees == trees) & (df.candidate == index)].to_dict(
            "records"
        )
    choices["paired40"] = df[(df.trees == 40) & (df.candidate == 6)].to_dict("records")
    (OUT / "locked.json").write_text(json.dumps(choices, indent=2))


if __name__ == "__main__":
    search()
