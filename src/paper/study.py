"""Fixed training and validation stage. No post-2010 inputs to fitting."""

import gc
import json
import random
import threading
from pathlib import Path

import numpy as np
import pandas as pd
import psutil
from sklearn.metrics import precision_recall_curve

from src.security.policy import trace
from src.security.target import pick
from src.team.models import BAG, FRAME, C, metrics, sites, threshold, train, tree
from src.validation.bench import CYC, DEFAULT, XGB

P = Path("docs/paper")
R = Path("results/paper")
H = json.loads(Path("configs/paper.json").read_text())
SEEDS = H["seeds"]
GRID = [dict(zip(H["fields"], g, strict=True)) for g in H["grid"]]
assert all(H[k] == C[k] for k in ("validation", "test", "mode", "clients"))
assert __debug__


def prepare():
    from src.team.final import audit, load

    f, tr, v, t, xs = load()
    audit(f, tr, v, t, xs)
    for key, x in features(xs).items():
        np.save(R / (key + ".npy"), x[: t.argmax()])
    for seed in SEEDS:
        shards = sites(f, tr, seed)
        assert len(set.union(*(set(f.department.iloc[i]) for i in shards))) == sum(
            f.department.iloc[i].nunique() for i in shards
        )
    print("Labels, prefix features, partitions verified", flush=True)


def features(xs):
    base, history, meta = xs
    # Current and prior deviations of selected counts, 10 contributor descriptors,
    # 14-active-day fast minus older means and current minus older counts.
    ix = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15])
    return {
        "core": base,
        "current": base[:, :16],
        "compact": np.column_stack(
            [
                base[:, np.r_[ix, ix + 16]],
                meta[:, 48:58],
                history[:, 120:126],
                history[:, 132:138],
            ]
        ),
        "metadata": meta,
        "rich": np.column_stack([meta, history[:, 120:144]]),
    }


def cuts(y, p, users):
    raw = threshold(y, p)
    risk = trace(users, p, raw, H["alpha"])
    precision, recall, levels = precision_recall_curve(y, risk)
    fp = (len(y) - np.searchsorted(np.sort(risk), levels)) - np.rint(
        recall[:-1] * y.sum()
    )
    fpr = fp / (len(y) - y.sum())
    ok = (precision[:-1] >= H["precision_floor"]) & (fpr <= H["fpr_limit"])
    ba = (recall[:-1] + 1 - fpr) / 2
    opts = {"F1": pick(y, risk, 1), "F2": pick(y, risk, 2)}
    if ok.any():
        opts["bounded"] = levels[np.argmax(np.where(ok, ba, -np.inf))]
    return raw, risk, opts


def quiet():
    for _ in range(180):
        used = psutil.cpu_percent(interval=0.5)
        if used <= 30:
            return used
    raise RuntimeError("Machine busy. Resume on quieter host.")


def fit(method, idx, seed, f, tag=None, merge=None):
    path = R / f"{tag}_{seed}" if tag else R / f"{method}-{idx}-{seed}"
    if path.with_suffix(".csv").exists():
        return
    g = GRID[idx]
    x = np.load(R / (g["features"] + ".npy"), mmap_mode="r")
    tr = f.date.lt(H["validation"]).to_numpy()
    y = f.scenario.gt(0).to_numpy("int32")
    ids = [np.flatnonzero(tr)] if method == XGB else sites(f, tr, seed)
    shards = [(x[i], y[i]) for i in ids]
    val = (x[~tr], y[~tr])
    cfg = dict(
        DEFAULT, **g, merge=merge, sampling={"min_child_weight": g["min_child_weight"]}
    )
    gc.collect()
    busy = quiet()
    proc = psutil.Process()
    rss = [proc.memory_info().rss]
    stop = threading.Event()

    def watch():
        while not stop.wait(0.01):
            rss.append(proc.memory_info().rss)

    worker = threading.Thread(target=watch)
    worker.start()
    try:
        raw, h, m = train(method, shards, val, seed, cfg)
    finally:
        stop.set()
        worker.join()
    path.with_suffix(".ubj").write_bytes(raw)
    model = tree(raw)
    p = model.inplace_predict(val[0])
    cut, risk, options = cuts(val[1], p, f.user[~tr])
    records = []
    for rule, a in options.items():
        records.append(
            dict(
                method=method,
                idx=idx,
                seed=seed,
                features=x.shape[1],
                trees=g["trees"],
                rounds=m["rounds"],
                rule=rule,
                raw=cut,
                cut=a,
                seconds=m["seconds"],
                pre_cpu=busy,
                rss_mb=max(rss) / 1e6,
                delta_mb=(max(rss) - rss[0]) / 1e6,
                model_bytes=len(raw),
                payload=m["payload"],
                **metrics(val[1], risk, a, f.scenario.to_numpy()[~tr]),
            )
        )
    pd.DataFrame(h).assign(seed=seed, idx=idx, method=method).to_csv(
        path.with_suffix(".curve"), index=False
    )
    pd.DataFrame(records).to_csv(path.with_suffix(".csv"), index=False)
    print(method, idx, seed, round(m["seconds"], 3), flush=True)


def batch(jobs):
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp(H["test"]))])
    assert len(f) == 246423
    random.Random(408).shuffle(jobs)
    for job in jobs:
        fit(*job, f)


if __name__ == "__main__":
    prepare()
    batch([(method, 0, s) for s in SEEDS for method in [CYC, BAG, XGB]])
