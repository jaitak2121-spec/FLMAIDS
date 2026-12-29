"""Fixed-budget, paired day-end study. Caller supplies one local shard per client."""

import io
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter as now

import numpy as np
import pandas as pd
import torch
import xgboost as xgb
from flwr.serverapp.strategy.strategy_utils import aggregate_bagging
from sklearn.metrics import average_precision_score

from src.models.train import network, tree
from src.unified.bagging import context_features
from src.unified.daily import FEATURES
from src.unified.learning import neural_step
from src.unified.run import FRAME, threshold
from src.unified.split import assign
from src.validation.audit import PUB, metrics

WORK = Path("results/validation")
SEEDS = [17, 29, 43, 59, 71, 83, 97, 107, 127, 149]
XGB, MLP, AVG, PROX, CYC, BAG = [
    "XGBoost",
    "MLP",
    "FedAvg",
    "FedProx",
    "FedXgbCyclic",
    "FedXgbBagging",
]
METHODS = [XGB, MLP, AVG, PROX, CYC, BAG]
TREES = [XGB, CYC, BAG]
DEFAULT = {
    "trees": 120,
    "depth": 5,
    "rate": 0.4,
    "weight": 5,
    "lambda": 1,
    "epochs": 10,
    "lr": 0.05,
    "mu": 0.1,
}
NET = {"hidden": [32, 16], "batch": 1024}


def prepare(f, mode, seed, n):
    # Offline simulator physically holds the frame. Compute summaries and histories per site.
    start = now()
    fit = f.date.lt("2010-11-01").to_numpy()
    val = (~fit) & f.date.lt("2011-01-01").to_numpy()
    users = assign(f.loc[fit, ["user", "department"]], seed, mode, n)
    nodes = f.user.map(users).to_numpy()
    assert np.isfinite(nodes).all()
    raw = np.empty((len(f), 16))
    extra = np.empty((len(f), 32), dtype="f")
    moments = []
    profile = []
    idx = []
    y = f.scenario.gt(0).astype("int32").to_numpy()
    for j in range(1, n + 1):
        m = nodes == j
        site = f.loc[m, ["user", "date", *FEATURES]]
        raw[m] = np.log1p(site[FEATURES].to_numpy(float))
        extra[m] = context_features(site)
        ids = np.flatnonzero(m & fit)
        assert len(ids)
        idx.append(ids)
        a = raw[ids]
        moments.append([a.sum(0), (a * a).sum(0)])
        profile.append(
            {
                "seed": seed,
                "mode": mode,
                "clients": n,
                "node": j,
                "users": site.user.nunique(),
                "days": len(ids),
                "positive": int(y[ids].sum()),
            }
        )
    mean, sq = np.sum(moments, axis=0) / sum(map(len, idx))
    x = np.column_stack(
        [(raw - mean) / np.sqrt(np.maximum(sq - mean**2, 1e-15)), extra]
    ).astype("f")
    assert np.isfinite(x).all()
    np.testing.assert_array_equal(np.sort(np.concatenate(idx)), np.flatnonzero(fit))
    shards = [(x[i], y[i]) for i in idx]
    return shards, (x[val], y[val]), profile, now() - start


def pack(net):
    buf = io.BytesIO()
    torch.save(net.state_dict(), buf)
    return buf.getvalue()


def loadnet(payload, width=48):
    net = network(width, NET)
    net.load_state_dict(torch.load(io.BytesIO(payload), weights_only=True))
    return net


def infer(model, x):
    if isinstance(model, xgb.Booster):
        return model.inplace_predict(x)
    with torch.no_grad():
        return model(torch.from_numpy(x)).flatten().sigmoid().numpy()


def local_tree(data, raw, params, bag):
    t = now()
    model = tree(raw) if raw else None
    read = now() - t
    t = now()
    updated = xgb.train(
        params, data, num_boost_round=1, xgb_model=model, verbose_eval=False
    )
    fit = now() - t
    t = now()
    out = (
        updated[updated.num_boosted_rounds() - 1 :].save_raw(raw_format="json")
        if bag
        else updated.save_raw(raw_format="ubj")
    )
    return bytes(out), fit, read, now() - t


def local_net(shard, raw, c, mu):
    t = now()
    net = loadnet(raw, shard[0].shape[1])
    read = now() - t
    t = now()
    steps = neural_step(net, *shard, c, mu)
    fit = now() - t
    t = now()
    out = pack(net)
    return out, fit, read, now() - t, steps


def train(name, shards, val, seed, c, parallel=True, offline=False):
    torch.manual_seed(seed)
    central = name in [XGB, MLP]
    is_tree = name in TREES
    bag = name == BAG
    k = len(shards)
    assert not central or k == 1
    visits = list(range(k))
    random.Random(seed).shuffle(visits)
    steps = c["trees"] // (k if bag else 1) if is_tree else c["epochs"]
    weight = sum(int(y.sum()) for x, y in shards)
    args = dict(
        **NET,
        rate=c["lr"],
        method=name,
        weight=float(np.sqrt((sum(len(y) for x, y in shards) - weight) / weight)),
    )
    params = {
        "objective": "binary:logistic",
        "tree_method": "hist",
        "seed": seed,
        "base_score": 0.5,
        "nthread": c.get("threads", 1),
        "max_depth": c["depth"],
        "eta": c["rate"] / (k if bag else 1),
        "scale_pos_weight": c["weight"],
        "reg_lambda": c["lambda"],
    }
    t = now()
    data = (
        [xgb.DMatrix(x, label=y, nthread=c.get("threads", 1)) for x, y in shards]
        if is_tree
        else shards
    )
    params.update(c.get("sampling", {}))
    model = None if is_tree else network(shards[0][0].shape[1], NET)
    raw = b"" if is_tree or central else pack(model)
    pool = ThreadPoolExecutor(max_workers=min(5, k)) if bag and parallel else None
    totals = {
        "setup_s": now() - t,
        "client_s": 0.0,
        "aggregate_s": 0.0,
        "encode_s": 0.0,
        "decode_s": 0.0,
        "copy_s": 0.0,
        "payload": 0,
        "exposures": 0,
        "updates": 0,
    }
    history = []
    elapsed = totals["setup_s"]
    for step in range(1, steps + 1):
        t = now()
        ids = [visits[(step - 1) % k]] if name == CYC else list(range(k))
        if offline and step % 3 == 0:
            ids.remove((step // 3 - 1) % k)
        totals["exposures"] += sum(len(shards[i][1]) for i in ids)
        if central:
            if is_tree:
                if model is None:
                    model = xgb.Booster(params, cache=[data[0]])
                model.update(data[0], step - 1)
                totals["updates"] += 1
            else:
                totals["updates"] += neural_step(model, *shards[0], args, 0.0)
            totals["client_s"] += now() - t
        else:
            stamp = now()
            down = (
                [raw] * len(ids)
                if c.get("merge")
                else [memoryview(raw).tobytes() for i in ids]
            )
            totals["copy_s"] += now() - stamp
            if is_tree:
                param = {**params, "eta": c["rate"] / len(ids)} if bag else params
                inputs = [
                    (
                        data[i],
                        p,
                        dict(param, seed=seed + 17 * step + i)
                        if c.get("sampling")
                        else param,
                        bag,
                    )
                    for i, p in zip(ids, down)
                ]
                if pool:
                    jobs = [pool.submit(local_tree, *a) for a in inputs]
                    responses = [j.result() for j in jobs]
                else:
                    responses = [local_tree(*a) for a in inputs]
            else:
                responses = [
                    local_net(data[i], p, args, c["mu"] if name == PROX else 0.0)
                    for i, p in zip(ids, down)
                ]
            totals["client_s"] += sum(a[1] for a in responses)
            totals["decode_s"] += sum(a[2] for a in responses)
            totals["encode_s"] += sum(a[3] for a in responses)
            totals["updates"] += len(ids) if is_tree else sum(a[4] for a in responses)
            stamp = now()
            up = (
                [a[0] for a in responses]
                if c.get("merge")
                else [memoryview(a[0]).tobytes() for a in responses]
            )
            totals["copy_s"] += now() - stamp
            totals["payload"] += sum(map(len, up + down))
            stamp = now()
            if bag and c.get("merge"):
                raw = c["merge"](raw, up)
            elif bag:
                for p in up:
                    raw = aggregate_bagging(raw, p)
            elif name == CYC:
                raw = up[0]
            else:
                states = [torch.load(io.BytesIO(p), weights_only=True) for p in up]
                weights = np.array([len(shards[i][1]) for i in ids], float)
                weights /= weights.sum()
                model.load_state_dict(
                    {
                        key: sum(s[key] * float(w) for s, w in zip(states, weights))
                        for key in states[0]
                    }
                )
                raw = pack(model)
            totals["aggregate_s"] += now() - stamp
        elapsed += now() - t
        if step == steps or not is_tree or (step * (k if bag else 1)) % 10 == 0 or bag:
            if is_tree and not central:
                model = tree(raw)
            pred = infer(model, val[0])
            history.append(
                {
                    "step": step,
                    "trees": model.num_boosted_rounds() if is_tree else 0,
                    "seconds": elapsed,
                    "val_ap": average_precision_score(val[1], pred),
                    "exposures": totals["exposures"],
                }
            )
    t = now()
    if pool:
        pool.shutdown()
    final = bytes(model.save_raw(raw_format="ubj")) if is_tree else pack(model)
    totals["encode_s"] += now() - t
    elapsed += now() - t
    if is_tree:
        assert model.num_boosted_rounds() == totals["updates"]
    return (
        final,
        history,
        dict(
            **totals,
            seconds=elapsed,
            rounds=0 if central else steps,
            model_bytes=len(final),
            val_ap=history[-1]["val_ap"],
            threshold=threshold(val[1], pred),
        ),
    )


def run(root, seed, mode, n, names, config=DEFAULT, parallel=True, offline=False):
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    folder = WORK / root / f"{seed}-{mode}-{n}"
    folder.mkdir(exist_ok=True, parents=True)
    shards, val, profile, prep = prepare(
        f, "iid" if mode == "pooled" else mode, seed, n
    )
    (folder / "profile.json").write_text(json.dumps(profile))
    for name in names:
        lock = folder / f"{name}.json"
        if lock.exists():
            assert json.loads(lock.read_text())["config"] == config
            continue
        final, h, m = train(name, shards, val, seed, config, parallel, offline)
        (folder / f"{name}.model").write_bytes(final)
        rec = dict(
            seed=seed,
            mode=mode,
            clients=n,
            method=name,
            config=config,
            feature_s=prep,
            history=h,
            **m,
        )
        lock.write_text(json.dumps(rec))
        print(
            root,
            seed,
            mode,
            n,
            name,
            round(m["seconds"], 3),
            round(m["val_ap"], 4),
            flush=True,
        )


def evaluate(root):
    # This pass runs only after the entire comparison in this root is locked.
    f = pd.read_parquet(FRAME)
    tr = f.date.lt("2010-11-01").to_numpy()
    te = f.date.ge("2011-01-01").to_numpy()
    a = np.log1p(f[FEATURES].to_numpy(float))
    x = np.column_stack(
        [(a - a[tr].mean(0)) / a[tr].std(0), context_features(f)]
    ).astype("f")[te]
    s = f.scenario.to_numpy()[te]
    y = (s > 0).astype(int)
    rows = []
    history = []
    profiles = []
    for file in sorted((WORK / root).glob("*/*.json")):
        r = json.loads(file.read_text())
        if file.name == "profile.json":
            profiles.extend(r)
            continue
        key = {k: r[k] for k in ("seed", "mode", "clients", "method")}
        history.extend([{**key, **h} for h in r.pop("history")])
        r.update(r.pop("config"))
        data = file.with_suffix(".model").read_bytes()
        model = tree(data) if r["method"] in TREES else loadnet(data)
        t = now()
        p = infer(model, x)
        r["inference_s"] = now() - t
        np.save(file.with_suffix(".npy"), p)
        rows.append({**r, **metrics(y, p, r["threshold"], s)})
    dest = PUB / root
    dest.mkdir(exist_ok=True)
    for name, records in [
        ("runs", rows),
        ("convergence", history),
        ("clients", profiles),
    ]:
        pd.DataFrame(records).to_csv(dest / f"{name}.csv", index=False)
    print(
        pd.DataFrame(rows)
        .groupby(["method", "mode", "clients"])[
            ["accuracy", "seconds", "recall", "f1", "fp"]
        ]
        .mean()
        .round(6)
    )


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    # Exclude one warmup per family from recorded repetitions.
    a = np.random.default_rng(1).normal(size=(256, 48)).astype("f")
    y = (a[:, 0] > 0).astype(int)
    for m in (MLP, XGB):
        train(m, [(a, y)], (a, y), 17, dict(DEFAULT, trees=2, epochs=1))
    for seed in SEEDS[:5]:
        jobs = [
            ("pooled", 1, METHODS[:2]),
            ("department", 5, METHODS[2:]),
            ("iid", 5, METHODS[2:]),
        ]
        rng = random.Random(seed)
        rng.shuffle(jobs)
        for mode, n, names in jobs:
            rng.shuffle(names)
            run("primary", seed, mode, n, names)
    evaluate("primary")


if __name__ == "__main__":
    main()
