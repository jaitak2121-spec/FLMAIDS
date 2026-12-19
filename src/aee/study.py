"""Independent CERT organizational benchmark. Local simulation only."""

import json
import random
import sys
import tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, get_ident
from time import perf_counter

import indexed_bzip2
import numpy as np
import pandas as pd
import xgboost as xgb
from flwr.app import ConfigRecord, Message, MetricRecord, RecordDict
from flwr.supercore.task_identity import TaskIdentity
from sklearn.metrics import average_precision_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from src.aee.channel import Channel
from src.evaluation.metrics import score
from src.federated.fedxgb_cyclic.client import decode, encode
from src.federated.simulation import LocalGrid
from src.models.train import tree
from src.unified.bagging import context_features
from src.unified.daily import FEATURES
from src.unified.learning import boost, get_strategy
from src.unified.run import FRAME, threshold
from src.unified.split import Shard, fingerprint

PRIVATE = Path("results/org_aee")
REPORT = Path("docs/daily/org_aee")
LDAP = Path("data/unified/ldap-local.csv")
SEEDS = [17, 29, 42]
TIERS = [1, 1, 2, 3, 1, 3, 1]
SIZES = [56, 210]
BAG = "FedXgbBagging"
CYCLE = "FedXgbCyclic"


def directory(archive):
    if not LDAP.exists():
        with (
            indexed_bzip2.open(str(archive), parallelization=5) as stream,
            tarfile.open(fileobj=stream, mode="r|", bufsize=2**20) as tar,
        ):
            for item in tar:
                if item.name == "r4.2/LDAP/2009-12.csv":
                    LDAP.write_bytes(tar.extractfile(item).read())
                    break
    return (
        pd.read_csv(LDAP, usecols=["user_id", "functional_unit"])
        .set_index("user_id", verify_integrity=True)
        .functional_unit
    )


def split(frame, org, seed, folder, extra):
    status = frame.groupby("user").scenario.max().gt(0)
    pool, test = train_test_split(
        status.index.to_numpy(), test_size=200, stratify=status, random_state=seed
    )
    train, val = train_test_split(
        pool, test_size=100, stratify=status.loc[pool], random_state=seed
    )
    masks = [frame.user.isin(g).to_numpy() for g in [train, val, test]]
    assert np.all(np.sum(masks, axis=0) == 1)
    units = frame.user.map(org).fillna("7 - Unknown")
    nodes = units.str[0].astype(int).to_numpy()
    raw = np.log1p(frame[FEATURES].to_numpy(float))
    x = np.column_stack(
        [StandardScaler().fit(raw[masks[0]]).transform(raw), extra]
    ).astype("float32")
    y = frame.scenario.gt(0).to_numpy("int32")
    shards = {}
    profiles = []
    for i in range(1, 8):
        mask = masks[0] & (nodes == i)
        path = folder / f"site-{i}.npz"
        assert mask.any() and units[mask].nunique() == 1
        np.savez(path, x=x[mask], y=y[mask], idx=np.flatnonzero(mask))
        shards[i] = Shard(i, path, fingerprint(path), int(mask.sum()))
        profiles.append(
            {
                "seed": seed,
                "client": i,
                "org": units[mask].iloc[0],
                "users": frame.user[mask].nunique(),
                "days": mask.sum(),
                "positive": y[mask].sum(),
                "tier": TIERS[i - 1],
            }
        )
    assert sum(p["days"] for p in profiles) == masks[0].sum()
    for name, mask in zip(["train", "val", "test"], masks):
        np.savez(
            folder / f"{name}.npz",
            x=x[mask],
            y=y[mask],
            scenario=frame.scenario.to_numpy()[mask],
            idx=np.flatnonzero(mask),
        )
        print(seed, name, mask.sum(), y[mask].sum(), flush=True)
    return shards, profiles


def fit_site(node, shard, down, up, packet, ctx, config, gate):
    raw = down.open(packet, ctx)
    x, y = shard.load(node)
    if gate:
        gate.wait(timeout=90)
    start = perf_counter()
    update = boost(raw, x, y, config)
    end = perf_counter()
    return up.seal(update, ctx), len(x), get_ident(), start, end


def observation(model, x, y, folder, trees):
    p = model.inplace_predict(x)
    cutoff = threshold(y, p)
    metrics = score(y, p, cutoff)
    if trees in SIZES:
        model.save_model(folder / f"{trees}.ubj")
    return {
        "trees": trees,
        "threshold": cutoff,
        "val_f1": metrics["f1"],
        "val_pr_auc": metrics["pr_auc"],
        "val_ap": average_precision_score(y, p),
    }


def fit(folder, seed, method, shards):
    out = folder / method
    out.mkdir(exist_ok=True)
    with np.load(folder / "val.npz") as data:
        x, y = data["x"], data["y"]
    if method == "XGBoost":
        with np.load(folder / "train.npz") as z:
            t = perf_counter()
            mat = xgb.DMatrix(z["x"], label=z["y"], nthread=1)
        model = None
        rows = []
        seconds = 0
        for size in SIZES:
            model = xgb.train(
                {
                    "objective": "binary:logistic",
                    "tree_method": "hist",
                    "nthread": 1,
                    "seed": seed,
                    "eta": 0.4,
                    "max_depth": 5,
                    "scale_pos_weight": 5,
                    "base_score": 0.5,
                },
                mat,
                num_boost_round=size - (model.num_boosted_rounds() if model else 0),
                xgb_model=model,
            )
            seconds += perf_counter() - t
            rows.append(
                dict(
                    step=0,
                    seconds=seconds,
                    wire_bytes=0,
                    crypto_ms=0,
                    **observation(model, x, y, out, size),
                )
            )
            t = perf_counter()
        return rows

    random.seed(seed)
    TaskIdentity.run_id, TaskIdentity.node_id, TaskIdentity.task_id = seed, 0, 1
    config = {
        "method": method,
        "seed": seed,
        "clients": 7,
        "depth": 5,
        "rate": 0.4,
        "weight": 5,
    }
    strategy = get_strategy(config)
    grid = LocalGrid(7)
    channels = {
        (i, d): Channel(TIERS[i - 1], f"{method}/{seed}/{i}/{d}")
        for i in grid.nodes
        for d in ["down", "up"]
    }
    params = encode(b"")
    count = seconds = crypto = volume = 0
    rows = []
    with ThreadPoolExecutor(max_workers=7) as pool:
        for step in range(1, 1 + (30 if method == BAG else 210)):
            t = perf_counter()
            msgs = sorted(
                strategy.configure_train(step, params, ConfigRecord(), grid),
                key=lambda m: m.metadata.dst_node_id,
            )
            ids = [m.metadata.dst_node_id for m in msgs]
            assert ids == grid.nodes if method == BAG else len(ids) == 1
            gate = Barrier(7) if method == BAG else None
            ctx = step.to_bytes(4, "big")
            jobs = []
            for m, i in zip(msgs, ids):
                down, up = channels[i, "down"], channels[i, "up"]
                raw = decode(m.content["arrays"])
                assert raw == decode(params)
                packet = down.seal(raw, ctx)
                volume += len(packet)
                jobs.append(
                    pool.submit(
                        fit_site, i, shards[i], down, up, packet, ctx, config, gate
                    )
                )
            updates = [job.result() for job in jobs]
            assert len({u[2] for u in updates}) == len(ids)
            replies = []
            for m, i, (packet, n, *_) in zip(msgs, ids, updates):
                volume += len(packet)
                update = channels[i, "up"].open(packet, ctx)
                assert tree(update).num_boosted_rounds() == (
                    1 if method == BAG else step
                )
                replies.append(
                    Message(
                        content=RecordDict(
                            {
                                "arrays": encode(update),
                                "metrics": MetricRecord(
                                    {"num-examples": n, "steps": 1}
                                ),
                            }
                        ),
                        reply_to=m,
                    )
                )
            params = strategy.aggregate_train(step, replies)[0]
            model = tree(decode(params))
            count += len(ids)
            assert model.num_boosted_rounds() == count
            seconds += perf_counter() - t
            crypto = sum(c.ns for c in channels.values()) / 1e6
            row = dict(
                step=step,
                clients=" ".join(map(str, ids)),
                seconds=seconds,
                wire_bytes=volume,
                crypto_ms=crypto,
                overlap=min(u[4] for u in updates) - max(u[3] for u in updates),
                **observation(model, x, y, out, count),
            )
            rows.append(row)
            if count in SIZES:
                print(seed, method, count, row["val_pr_auc"], row["val_f1"], flush=True)
    if method == CYCLE:
        for j in range(0, 210, 7):
            assert sorted(int(r["clients"]) for r in rows[j : j + 7]) == grid.nodes
    for ch in channels.values():
        assert ch.sent == ch.received
        ch.revoke()
    return rows


def main():
    REPORT.mkdir(parents=True, exist_ok=True)
    org = directory(
        Path(sys.argv[1]).expanduser()
        if len(sys.argv) > 1
        else Path.home() / "Downloads/r4.2.tar.bz2"
    )
    frame = pd.read_parquet(FRAME)
    extra = context_features(frame)
    logs = []
    profiles = []
    for seed in SEEDS:
        folder = PRIVATE / str(seed)
        folder.mkdir(parents=True, exist_ok=True)
        shards, profile = split(frame, org, seed, folder, extra)
        profiles.extend(profile)
        for method in (BAG, CYCLE, "XGBoost"):
            lock = folder / method / "history.json"
            if not lock.exists():
                rows = fit(folder, seed, method, shards if method != "XGBoost" else {})
                lock.write_text(json.dumps(rows, indent=2))
            for row in json.loads(lock.read_text()):
                logs.append(dict(seed=seed, method=method, **row))
    pd.DataFrame(logs).to_csv(REPORT / "validation.csv", index=False)
    pd.DataFrame(profiles).to_csv(REPORT / "silos.csv", index=False)
    (PRIVATE / "locked.json").write_text(
        json.dumps([r for r in logs if r["trees"] in SIZES], indent=2)
    )


if __name__ == "__main__":
    main()
