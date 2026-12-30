"""Company-local feature preparation and federated model coordination."""

import os
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
import xgboost as xgb
from src.validation.bench import BAG, tree, local_tree
from src.companies.protocol import FEATURES
from src.unified.bagging import context_features
from src.paper.merge import merge_round

OUT = Path(os.environ.get("FLMAIDS_OUTPUT", "results/local_demo"))
SEEDS = [17, 29, 43, 59, 71]


def features(df):
    frame = df[["date", "user", *FEATURES]]
    return np.column_stack(
        [np.log1p(frame[FEATURES].to_numpy(float)), context_features(frame)]
    ).astype("f")


def update(data, raw, params, bag):
    # The existing Bagging worker returns a JSON delta. Use UBJ on both simulated links.
    delta = local_tree(data, raw, params, bag)[0]
    return bytes(tree(delta).save_raw("ubj")) if bag else delta


def matrix(f, kind):
    if kind == "profile":
        return np.column_stack(
            [matrix(f, "variation_history_core"), profile(f)]
        ).astype("f")
    if kind.startswith("variation_"):
        base = matrix(f, kind.removeprefix("variation_"))
        return np.column_stack([base, variation(f)]).astype("f")
    if kind.startswith("history_"):
        extra = history(f)
        return np.column_stack([matrix(f, kind[8:]), extra]).astype("f")
    base = features(f)
    if kind == "core":
        return base
    # Empirical background rates use only completed earlier days of this user.
    z = f[FEATURES].astype(float)
    n = f.groupby("user").cumcount()
    prior = (z.groupby(f.user).cumsum() - z).div(n.clip(lower=1), axis=0)
    residual = (z - prior) / np.sqrt(1 + prior)
    fractions = np.column_stack(
        [f[k + "_offhours"] / (1 + f[k]) for k in FEATURES[:5]]
        + [f.attachments / (1 + f.email), np.log1p(f.mail_bytes / (1 + f.email))]
    )
    return np.column_stack([base, residual, fractions]).astype("f")


class Company:
    def __init__(self):
        self.updates = 0

    def learn(self, raw, params, bag, local):
        if local == 1:
            result = update(self.data, raw, params, bag)
        else:
            m = xgb.train(
                params,
                self.data,
                num_boost_round=local,
                xgb_model=tree(raw) if raw else None,
            )
            result = bytes(
                (m[m.num_boosted_rounds() - local :] if bag else m).save_raw("ubj")
            )
        self.updates += local
        return result

    def predict(self, raw, window):
        x, y = self.windows[window]
        return y, tree(raw).inplace_predict(x)


def aggregate(raw, replies, bag, local):
    if not bag:
        return replies[0]
    base = bytes(tree(raw).save_raw("json")) if raw else b""
    parts = []
    for reply in replies:
        model = tree(reply)
        if model.num_boosted_rounds() != local:
            raise ValueError("Unexpected delta")
        parts.extend(bytes(model[i : i + 1].save_raw("json")) for i in range(local))
    return bytes(tree(merge_round(base, parts)).save_raw("ubj"))


def train(
    nodes, method, idx, seed, links=None, display=False, *, settings, progress=None
):
    rule, depth, weight, rate, local = settings
    factors = np.ones(len(nodes))
    if rule == "sqrt_size":
        factors = np.sqrt([node.data.num_row() for node in nodes])
        factors /= factors.mean()
    bag = method == BAG
    order = list(range(5))
    random.Random(seed).shuffle(order)
    raw = b""
    steps = 120 // local // (5 if bag else 1)
    up = down = 0
    start = perf_counter()
    for node in nodes:
        node.updates = 0
    with ThreadPoolExecutor(5) as workers:
        for step in range(steps):
            ids = order if bag else [order[step % 5]]
            jobs = []
            for i in ids:
                params = {
                    "objective": "binary:logistic",
                    "base_score": 0.5,
                    "tree_method": "hist",
                    "nthread": 1,
                    "max_depth": depth,
                    "eta": float(rate * factors[i] / len(ids)),
                    "scale_pos_weight": weight,
                    "reg_lambda": 1,
                    "subsample": 0.9,
                    "colsample_bytree": 0.9,
                    "seed": seed * 1000 + 100 * order.index(i) + nodes[i].updates,
                }
                args = (params, bag, local)
                if links is None:
                    jobs.append(workers.submit(nodes[i].learn, raw, *args))
                else:
                    jobs.append(workers.submit(links.exchange, i, raw, args))
            replies = [job.result() for job in jobs]
            down += len(raw) * len(ids)
            up += sum(map(len, replies))
            raw = aggregate(raw, replies, bag, local)
            if progress:
                progress(idx, step + 1, steps, [n.updates for n in nodes], up + down)
            if display and (step == 0 or (step + 1) % max(1, steps // 6) == 0):
                print(
                    f"Step {step + 1}/{steps} | trees contributed "
                    + "  ".join(f"{n.name} {n.updates}" for n in nodes),
                    flush=True,
                )
    elapsed = perf_counter() - start
    if tree(raw).num_boosted_rounds() != 120 or any(n.updates != 24 for n in nodes):
        raise RuntimeError("Invalid contribution budget")
    return raw, {
        "train_s": elapsed,
        "upload_bytes": up,
        "download_bytes": down,
        "model_bytes": len(raw),
        "steps": steps,
    }


def history(f):
    """Personal activity changes adjusted for the overall daily workload."""
    if (
        not f.date.is_monotonic_increasing
        or f.duplicated(["user", "date"]).any()
        or not f.groupby("user").date.diff().dropna().gt(pd.Timedelta(0)).all()
    ):
        raise ValueError("Require ordered unique local account-days")
    z = f[FEATURES[:5]].astype(float)
    late = f[FEATURES[5:10]].sum(axis=1)
    z["late"] = late
    z["attachments"] = f.attachments
    users = f.user
    n = f.groupby("user").cumcount().clip(lower=1)
    prior = (z.groupby(users).cumsum() - z).div(n, axis=0)
    # Robust work intensity across file, web and mail. Subtract common activity.
    load = (
        (1 + z[["file", "http", "email"]]) / (1 + prior[["file", "http", "email"]])
    ).median(axis=1)
    expected = prior.mul(load, axis=0)
    expected["attachments"] = prior.attachments * (1 + z.email) / (1 + prior.email)
    expected["late"] = (
        prior.late
        * (1 + z.iloc[:, :5].sum(axis=1))
        / (1 + prior.iloc[:, :5].sum(axis=1))
    )
    delta = (z - expected) / np.sqrt(1 + expected)
    last = delta.groupby(users).shift().fillna(0)
    return np.column_stack([delta, last, np.minimum(delta, last), delta + last])


def variation(f):
    """Current deviations from personal log-count history. No future moments."""
    u = f.user
    z = np.log1p(f[FEATURES[:10] + ["attachments"]].astype(float))
    n = f.groupby("user").cumcount()

    def earlier_mean(a):
        return (a.groupby(u).cumsum() - a).div(n.clip(lower=1), axis=0)

    avg = earlier_mean(z)
    var = (earlier_mean(z * z) - avg**2).clip(lower=0)
    delta = (z - avg) / np.sqrt(var + 0.1)
    delta.loc[n < 7] = 0
    return np.column_stack([delta, delta.max(axis=1), delta.clip(lower=0).mean(axis=1)])


def profile(f):
    """Cross-channel contrasts and repeated exceptional behavior on active days."""
    users = f.user
    z = f[FEATURES[:5]].astype(float)
    z["attachments"] = f.attachments
    z["late"] = f[FEATURES[5:10]].sum(axis=1)
    z["total"] = z[FEATURES[:5]].sum(axis=1)
    prior = z.groupby(users).cumsum() - z
    n = f.groupby("user").cumcount()
    # Estimate expected relative activity from the employee's prior observations.
    pairs = [
        ("file", "http"),
        ("file", "email"),
        ("http", "email"),
        ("email", "http"),
        ("attachments", "email"),
        ("device", "http"),
        ("logon", "email"),
        ("late", "total"),
    ]
    contrasts = []
    for numerator, denominator in pairs:
        ratio = (1 + prior[numerator]) / (1 + prior[denominator])
        expected = ratio * z[denominator]
        contrasts.append(
            (z[numerator] - expected) / np.sqrt(1 + expected * (1 + ratio))
        )
    a = pd.DataFrame(np.column_stack(contrasts), index=f.index)
    a.loc[n < 7] = 0
    # File/removable media, mail/attachments, web/sessions. No intent fields.
    joint = pd.DataFrame(
        {
            i: a[[j, k]].clip(lower=0).sum(axis=1) + a[7].clip(lower=0)
            for i, (j, k) in enumerate([(1, 5), (3, 4), (2, 6)])
        }
    )
    previous = joint.groupby(users).shift().fillna(0)
    older = joint.groupby(users).shift(2).fillna(0)
    return np.column_stack(
        [
            a,
            joint,
            previous,
            np.minimum(joint, previous),
            joint + previous + older,
            joint.max(axis=1),
            np.minimum(joint, previous).max(axis=1),
        ]
    )
