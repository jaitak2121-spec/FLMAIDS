"""Equal tree budgets, local fitting, validation-only thresholds and measured UBJ transfers."""

import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import average_precision_score, confusion_matrix

from src.departments.generate import DATA, FEATURES, PROFILES, split
from src.unified.bagging import context_features
from src.validation.bench import (
    BAG,
    CYC,
    aggregate_bagging,
    local_tree,
    threshold,
    tree,
)

OUT = Path("results/14_synthetic_clients")
SEEDS = [17, 29, 43, 59, 71, 83, 97, 107, 127, 149]
TREES = 120


def features(df):
    frame = df[["date", "user", *FEATURES]]
    return np.column_stack(
        [np.log1p(frame[FEATURES].to_numpy(float)), context_features(frame)]
    ).astype("f")


def load():
    shards = {}
    profile = []
    users = set()
    for dept in PROFILES:
        df = pd.read_csv(DATA / f"{dept}.csv", parse_dates=["date"])
        assert df.department.eq(dept).all() and users.isdisjoint(df.user)
        users.update(df.user)
        assert df.label.eq(df.scenario.gt(0)).all()
        x = features(df)
        y = df.label.to_numpy("i")
        parts = split(df.date)
        shards[dept] = {}
        for key in ("train", "validation", "test"):
            m = parts == key
            assert len(np.unique(y[m])) == 2
            shards[dept][key] = (x[m], y[m])
            profile.append(
                {
                    "department": dept,
                    "split": key,
                    "rows": int(m.sum()),
                    "positive": int(y[m].sum()),
                    "employees": df.user[m].nunique(),
                    "prevalence": y[m].mean(),
                }
            )
    return shards, pd.DataFrame(profile)


def update(data, raw, params, bag):
    # The existing Bagging worker returns a JSON delta. Use UBJ on both simulated links.
    delta = local_tree(data, raw, params, bag)[0]
    return bytes(tree(delta).save_raw("ubj")) if bag else delta


def fit(shards, method, seed):
    assert method in (BAG, CYC) and len(shards) == 5
    bag = method == BAG
    order = list(shards)
    random.Random(seed).shuffle(order)
    steps = TREES // 5 if bag else TREES
    params = {
        "objective": "binary:logistic",
        "base_score": 0.5,
        "tree_method": "hist",
        "max_depth": 5,
        "eta": 0.4 / 5 if bag else 0.4,
        "scale_pos_weight": 5,
        "reg_lambda": 1,
        "nthread": 1,
        "subsample": 0.9,
        "colsample_bytree": 0.9,
    }
    start = perf_counter()
    data = {k: xgb.DMatrix(x, label=y, nthread=1) for k, (x, y) in shards.items()}
    raw = b""
    visits = {k: 0 for k in order}
    logs = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        for i in range(steps):
            sites = order if bag else [order[i % 5]]
            pending = {}
            for name in sites:
                # Match random seed by department and its local update number.
                state = seed * 1000 + 100 * order.index(name) + visits[name]
                pending[name] = pool.submit(
                    update, data[name], raw, dict(params, seed=state), bag
                )
                visits[name] += 1
            replies = {name: job.result() for name, job in pending.items()}
            for name, reply in replies.items():
                logs.append(
                    {
                        "method": method,
                        "seed": seed,
                        "step": i + 1,
                        "department": name,
                        "visit": visits[name],
                        "local_rows": data[name].num_row(),
                        "upload": len(reply),
                        "download": len(raw),
                    }
                )
            if bag:
                base = bytes(tree(raw).save_raw("json")) if raw else b""
                for reply in replies.values():
                    base = aggregate_bagging(base, bytes(tree(reply).save_raw("json")))
                raw = bytes(tree(base).save_raw("ubj"))
            else:
                raw = replies[sites[0]]
    seconds = perf_counter() - start
    model = tree(raw)
    assert model.num_boosted_rounds() == TREES and set(visits.values()) == {24}
    upload = sum(r["upload"] for r in logs)
    download = sum(r["download"] for r in logs)
    return (
        model,
        {
            "rounds": steps,
            "train_s": seconds,
            "model_bytes": len(raw),
            "upload_bytes": upload,
            "download_bytes": download,
            "payload_mb": (upload + download) / 1e6,
        },
        logs,
    )


def counts(y, p, cut):
    tn, fp, fn, tp = map(int, confusion_matrix(y, p >= cut, labels=[0, 1]).ravel())
    return {
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "accuracy": (tn + tp) / len(y),
        "balanced_accuracy": (tp / (tp + fn) + tn / (tn + fp)) / 2,
        "precision": tp / max(tp + fp, 1),
        "recall": tp / (tp + fn),
        "f1": 2 * tp / (2 * tp + fp + fn),
        "fpr": fp / (fp + tn),
        "average_precision": average_precision_score(y, p),
    }


def predictions(model, shards, key):
    return {k: (d[key][1], model.inplace_predict(d[key][0])) for k, d in shards.items()}


def pooled(per_site):
    return tuple(np.concatenate(v) for v in zip(*per_site.values(), strict=True))


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    shards, profile = load()
    train = {k: d["train"] for k, d in shards.items()}
    runs, local, ledger = [], [], []
    for j, seed in enumerate(SEEDS):
        for method in [BAG, CYC] if j % 2 == 0 else [CYC, BAG]:
            model, cost, log = fit(train, method, seed)
            ledger.extend(log)
            val = pooled(predictions(model, shards, "validation"))
            cut = threshold(*val)
            pred = predictions(model, shards, "test")
            info = {"method": method, "seed": seed, "threshold": cut}
            for dept, values in pred.items():
                local.append({**info, "department": dept, **counts(*values, cut)})
            runs.append({**info, **cost, **counts(*pooled(pred), cut)})
            print(seed, method, cost["train_s"], flush=True)
    for filename, frame in [
        ("profile", profile),
        ("runs", pd.DataFrame(runs)),
        ("by_department", pd.DataFrame(local)),
        ("transfers", pd.DataFrame(ledger)),
    ]:
        frame.to_csv(OUT / f"{filename}.csv", index=False)


if __name__ == "__main__":
    run()
