"""Frozen-window FedXgbBagging + AEE sensitivity experiment."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

from src.security.access import replay
from src.security.policy import trace
from src.unified.split import assign
from src.validation.bench import (
    BAG,
    DEFAULT,
    FEATURES,
    FRAME,
    SEEDS,
    WORK,
    context_features,
    metrics,
    threshold,
    train,
    tree,
)
from src.validation.eligibility import proxy

OUT = Path("results/security/target")
DOC = Path("docs/security")
CONFIGS = {"history": (5, 5, 120), "deep": (7, 10, 180), "light": (4, 2, 180)}
PLUS = {"metadata": (5, 5, 120), "regular": (4, 2, 180)}


def metadata(f, base):
    cols = [
        "file_exe",
        "file_doc",
        "file_zip",
        "n_pcs",
        "email_ext_att",
        "http_job",
        "http_competitor",
        "http_cloud",
        "first_logon_hour",
        "last_logoff_hour",
    ]
    aux = pd.read_csv(
        "results/security/pr-features.csv.gz",
        usecols=["user", "day", *cols],
        parse_dates=["day"],
    )
    j = f[["user", "date"]].merge(
        aux.rename(columns={"day": "date"}),
        how="left",
        validate="1:1",
        on=["user", "date"],
        indicator=True,
    )
    assert j._merge.eq("both").all()
    u = j.user
    z = j[cols].fillna(0).astype(float)
    z["usb"] = f.Connect.to_numpy()
    n = j.groupby("user").cumcount()
    past = z.groupby(u).cumsum() - z
    avg = past.div(n.clip(lower=1), axis=0)
    recent = (past - past.groupby(u).shift(7, fill_value=0)).div(n.clip(1, 7), axis=0)
    return np.column_stack([base[:, :48], z, z - avg, recent, recent - avg]).astype("f")


def matrix(f):
    tr = f.date.lt("2010-11-01")
    a = np.log1p(f[FEATURES].to_numpy(float))
    base = np.column_stack(
        [(a - a[tr].mean(0)) / a[tr].std(0), context_features(f)]
    ).astype("f")
    u = f.user
    n = f.groupby("user").cumcount()
    cols = [
        "Connect",
        "file",
        "file_offhours",
        "device_offhours",
        "http_offhours",
        "Logon",
    ]
    events = f[cols].astype(float)
    z = pd.concat([events, (events > 0).astype(float).add_suffix("_active")], axis=1)
    prev = z.groupby(u).cumsum() - z
    parts = [base]
    for k in [3, 14, 45]:
        old = prev.groupby(u).shift(k, fill_value=0)
        slow = old.div((n - k).clip(lower=1), axis=0)
        fast = (prev - old).div(n.clip(1, k), axis=0)
        parts.extend([slow, fast, fast - slow, z - slow])
    return np.column_stack(parts).astype("f")


def fit(plus=False):
    OUT.mkdir(parents=True, exist_ok=True)
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    x = matrix(f)
    if plus:
        x = metadata(f, x)
    tr = f.date.lt("2010-11-01").to_numpy()
    y = f.scenario.gt(0).to_numpy(dtype=int)
    for seed in SEEDS:
        nodes = f.user.map(
            assign(f.loc[tr, ["user", "department"]], seed, "department", 5)
        ).to_numpy()
        shards = [(x[tr & (nodes == i)], y[tr & (nodes == i)]) for i in range(1, 6)]
        assert sum(len(a) for a, b in shards) == tr.sum() and all(
            len(a) > 0 for a, b in shards
        )
        for name, (d, w, b) in (PLUS if plus else CONFIGS).items():
            path = OUT / f"{seed}-{name}.model"
            if path.exists():
                continue
            payload, _, info = train(
                BAG,
                shards,
                (x[~tr], y[~tr]),
                seed,
                dict(DEFAULT, depth=d, weight=w, trees=b),
            )
            path.write_bytes(payload)
            print(seed, name, info["val_ap"], flush=True)


def scores(name, seed, x):
    if name == "base":
        folder = (
            WORK
            / ("primary" if seed in SEEDS[:5] else "repeat")
            / f"{seed}-department-5"
        )
        path = folder / f"{BAG}.model"
        x = x[:, :48]
    else:
        path = OUT / f"{seed}-{name}.model"
    return tree(path.read_bytes()).inplace_predict(x)


def pick(y, risk, beta):
    p, r, levels = precision_recall_curve(y, risk)
    fb = (1 + beta**2) * p * r / np.maximum(beta**2 * p + r, 1e-15)
    return levels[fb[:-1].argmax()]


def persistence(ids, p):
    # Boost odds using a decaying summary of preceding active days only.
    prior = {}
    result = []
    for user, score in zip(ids, p, strict=True):
        prev = prior.get(user, 0.0)
        value = float(score)
        result.append(value * (1 + 8 * prev) / (1 + 8 * prev * value))
        prior[user] = 0.6 * prev + 0.4 * value
    return np.asarray(result)


def operating(y, p, cut):
    pos = p >= cut
    tp = int(y[pos].sum())
    fp = int(pos.sum()) - tp
    recall = tp / y.sum()
    return {
        "tp": tp,
        "fp": fp,
        "recall": recall,
        "precision": tp / max(tp + fp, 1),
        "f1": 2 * tp / (y.sum() + tp + fp),
        "balanced": (recall + 1 - fp / (len(y) - y.sum())) / 2,
    }


def candidates(seed, x, extra, ids):
    models = {k: scores(k, seed, x) for k in ["base", *CONFIGS]}
    models.update({k: scores(k, seed, extra) for k in PLUS})
    models["blend"] = np.mean(list(models.values()), axis=0)
    models.update({k + "_persist": persistence(ids, v) for k, v in models.items()})
    return models


def select():
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    mask = f.date.ge("2010-11-01")
    full = matrix(f)
    x = full[mask]
    extra = metadata(f, full)[mask]
    s = f.scenario.to_numpy()[mask]
    y = (s > 0).astype(int)
    ids = f.user[mask].tolist()
    rows = []
    for seed in SEEDS:
        models = candidates(seed, x, extra, ids)
        for name, p in models.items():
            raw = threshold(y, p)
            for alpha in [0.25, 0.5, 0.75]:
                risk = trace(ids, p, raw, alpha)
                for beta in [1, 1.5, 2]:
                    cut = pick(y, risk, beta)
                    rows.append(
                        dict(
                            seed=seed,
                            name=name,
                            alpha=alpha,
                            beta=beta,
                            raw=raw,
                            cut=cut,
                            **operating(y, risk, cut),
                        )
                    )
    table = pd.DataFrame(rows)
    keys = ["name", "alpha", "beta"]
    summary = table.groupby(keys)[
        ["balanced", "precision", "recall", "f1", "fp", "tp"]
    ].mean()
    print(summary.sort_values("f1", ascending=False).head(12).to_string())
    print(summary.sort_values("balanced", ascending=False).head(12).to_string())
    table.to_csv(OUT / "validation.csv", index=False)
    eligible = summary.query("precision>=.90 and f1>=.87")
    if eligible.empty:
        raise ValueError("No eligible validation configuration")
    # Prefer balanced accuracy with precision headroom for time drift.
    chosen = eligible.sort_values(["balanced", "f1"], ascending=False).index[0]
    print("Locked", chosen)
    table["chosen"] = (
        (table.name == chosen[0])
        & (table.alpha == chosen[1])
        & (table.beta == chosen[2])
    )
    table.to_csv(DOC / "target_validation.csv", index=False, mode="x")


def evaluate():
    lock = pd.read_csv(DOC / "target_validation.csv", float_precision="round_trip")
    chosen = lock[lock.chosen]
    assert (
        chosen.seed.tolist() == SEEDS
        and len(chosen[["name", "alpha", "beta"]].drop_duplicates()) == 1
    )
    f = pd.read_parquet(FRAME)
    mask = f.date.ge("2011-01-01")
    full = matrix(f)
    x = full[mask]
    extra = metadata(f, full)[mask]
    test = f[mask]
    ids = test.user.tolist()
    states = proxy(f)[-len(ids) :]
    rows = []
    for row in chosen.itertuples():
        name = row.name.removesuffix("_persist")
        if name == "blend":
            p = np.mean(
                [
                    scores(k, row.seed, extra if k in PLUS else x)
                    for k in ["base", *CONFIGS, *PLUS]
                ],
                axis=0,
            )
        else:
            p = scores(name, row.seed, extra if name in PLUS else x)
        if row.name.endswith("_persist"):
            p = persistence(ids, p)
        risk = trace(ids, p, row.raw, row.alpha)
        actions = np.array(replay(test, states, p, row.raw, row.alpha, row.cut))
        np.testing.assert_array_equal(actions == 4, risk >= row.cut)
        s = test.scenario.to_numpy()
        y = (s > 0).astype(int)
        m = metrics(y, risk, row.cut, s)
        rows.append(
            dict(
                seed=row.seed,
                name=row.name,
                alpha=row.alpha,
                beta=row.beta,
                step_up=int((actions == 3).sum()),
                **m,
                meets=m["precision"] >= 0.8399
                and m["f1"] >= 0.8674
                and m["balanced"] >= 0.97,
            )
        )
        print(row.seed, m["balanced"], m["precision"], m["f1"], flush=True)
    results = pd.DataFrame(rows)
    print(results.select_dtypes("number").agg(["mean", "std"]).T)
    results.to_csv(DOC / "target_test.csv", index=False, mode="x")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode in ("fit", "extra"):
        fit(mode == "extra")
    elif mode == "select":
        select()
    elif mode == "evaluate":
        evaluate()
    else:
        raise ValueError(mode)
