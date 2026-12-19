"""Day-end proxy for agent eligibility. No live requests are available."""

import os
from time import perf_counter_ns as tick

import numpy as np
import pandas as pd
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.validation.bench import (
    BAG,
    CYC,
    FEATURES,
    FRAME,
    PUB,
    WORK,
    XGB,
    context_features,
    tree,
)


def flags(history, authorized, incidents, recent):
    if (
        not history
        or history < 0
        or authorized is None
        or incidents is None
        or recent is None
    ):
        return True
    return bool(not authorized or incidents / history >= 0.05 or recent >= 2)


def proxy(f):
    users = f.user
    count = f.groupby("user").cumcount()
    seen = (f.file > 0).groupby(users).cumsum() - (f.file > 0).astype(int)
    event = ((f.file_offhours > 0) & (f.device_offhours > 0)).astype(int)
    prior = event.groupby(users).cumsum() - event
    recent = prior - prior.groupby(users).shift(7, fill_value=0)
    return list(zip(count, (f.file == 0) | (seen > 0), prior, recent))


def release(deny, cipher, body, aad):
    if deny:
        return None, 0, 0
    if cipher is None:
        return body, 0, 0
    t = tick()
    nonce = os.urandom(12)
    msg = cipher.encrypt(nonce, body, aad)
    mid = tick()
    clear = cipher.decrypt(nonce, msg, aad)
    return clear, mid - t, tick() - mid


def inputs():
    f = pd.read_parquet(FRAME)
    raw = np.log1p(f[FEATURES].to_numpy(float))
    tr = raw[f.date.lt("2010-11-01")]
    test = f.date.ge("2011-01-01")
    x = np.column_stack([(raw - tr.mean(0)) / tr.std(0), context_features(f)]).astype(
        "f"
    )
    return f[test], x[test], proxy(f)[-test.sum() :]


def main():
    f, x, state = inputs()
    y = f.scenario.to_numpy() > 0
    risk = np.array([flags(*v) for v in state])
    rows = []
    times = []
    body = bytes(4096)
    cipher = AESGCM.generate_key(bit_length=256)
    aead = AESGCM(cipher)
    sample = np.random.default_rng(19).choice(len(x), 1000, replace=False)
    for r in pd.read_csv(
        PUB / "primary/runs.csv", converters={"threshold": float}
    ).itertuples():
        if r.mode == "iid" or r.method not in (BAG, CYC, XGB):
            continue
        path = WORK / f"primary/{r.seed}-{r.mode}-{r.clients}/{r.method}"
        model = tree(path.with_suffix(".model").read_bytes())
        p = model.inplace_predict(x)
        np.testing.assert_array_equal(p, np.load(path.with_suffix(".npy")))
        for j, stage in enumerate(["detector", "eligibility", "access", "secured"]):
            alert = (p >= r.threshold) | (risk if j else False)
            deny = alert & (j >= 2)
            tp, fp = int(alert[y].sum()), int(alert[~y].sum())
            rows.append(
                {
                    "seed": r.seed,
                    "method": r.method,
                    "stage": stage,
                    "accuracy": (tp + np.sum(~alert & ~y)) / len(y),
                    "precision": tp / (tp + fp),
                    "recall": tp / y.sum(),
                    "f1": 2 * tp / (tp + fp + y.sum()),
                    "tp": tp,
                    "fp": fp,
                    "denied_bad": deny[y].sum(),
                    "denied_good": deny[~y].sum(),
                    "block_rate": deny[y].mean(),
                    "false_deny": deny[~y].mean(),
                }
            )
            for i in sample:
                start = tick()
                pred = model.inplace_predict(x[i : i + 1])[0] >= r.threshold
                a = tick()
                flag = flags(*state[i]) if j else False
                b = tick()
                block = j >= 2 and (pred or flag)
                c = tick()
                clear, enc, dec = release(
                    block, aead if j == 3 else None, body, b"demo"
                )
                end = tick()
                assert block == deny[i] and clear == (None if block else body)
                times.append(
                    (
                        r.method,
                        r.seed,
                        stage,
                        a - start,
                        b - a if j else 0,
                        c - b if j >= 2 else 0,
                        enc,
                        dec,
                        end - start,
                    )
                )
    pd.DataFrame(rows).to_csv(PUB / "eligibility.csv", index=False)
    latency = pd.DataFrame(
        times,
        columns=[
            "method",
            "seed",
            "stage",
            "inference_ns",
            "eligibility_ns",
            "decision_ns",
            "encrypt_ns",
            "decrypt_ns",
            "total_ns",
        ],
    )
    latency.to_csv(WORK / "latencies.csv", index=False)

    def p95(x):
        return x.quantile(0.95)

    def p99(x):
        return x.quantile(0.99)

    latency.groupby(["method", "stage"]).agg(
        {k: ["mean", "std", "median", p95, p99] for k in latency if k.endswith("_ns")}
    ).stack(level=0, future_stack=True).rename_axis(
        ["method", "stage", "component"]
    ).to_csv(PUB / "latency.csv")


if __name__ == "__main__":
    main()
