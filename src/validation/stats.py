"""Seed-level paired contrasts and shared test-account resampling."""

import numpy as np
import pandas as pd
from scipy.stats import t

from src.validation.bench import BAG, CYC, FRAME, MLP, PUB, TREES, WORK, XGB


def read(name):
    return pd.read_csv(
        PUB / (name + ".csv"),
        converters={"threshold": float} if name.endswith("runs") else {},
    )


def path(r):
    return WORK / f"primary/{r.seed}-{r.mode}-{r.clients}/{r.method}.npy"


def summary(df, keys, cols):
    rows = []
    for key, g in df.groupby(keys):
        for metric in cols:
            x = g[metric].dropna()
            n = len(x)
            if not n:
                continue
            m = x.mean()
            half = t.ppf(0.975, n - 1) * x.sem() if n > 1 else np.nan
            rows.append(
                dict(
                    zip(keys, key),
                    metric=metric,
                    n=n,
                    mean=m,
                    sd=x.std(),
                    median=x.median(),
                    p05=x.quantile(0.05),
                    p95=x.quantile(0.95),
                    p99=x.quantile(0.99),
                    low=m - half,
                    high=m + half,
                )
            )
    return pd.DataFrame(rows)


def main():
    df = read("primary/runs")
    allruns = pd.concat(
        [
            read(a + "/runs").assign(arm=a)
            for a in ["primary", "serial", "offline", "cpu5", "scale"]
        ]
    )
    ten = pd.concat([df[df.method.isin(TREES)], read("repeat/runs")])
    keys = ["arm", "method", "mode", "clients"]
    summary(
        pd.concat([allruns, ten.assign(arm="ten")]),
        keys,
        [k for k in df if k not in keys + ["seed"]],
    ).to_csv(PUB / "summary.csv", index=False)
    frames = []
    for a in ["tls", "primitives", "eligibility"]:
        f = read(a)
        keys = {
            "tls": ["method", "group"],
            "primitives": ["arm"],
            "eligibility": ["method", "stage"],
        }[a]
        f["arm"] = a
        frames.append(
            summary(
                f, keys, [k for k in f if k not in keys + ["trial", "arm", "seed"]]
            ).assign(arm=a)
        )
    pd.concat(frames).to_csv(PUB / "components.csv", index=False)
    pairs = []
    for k, g in allruns[allruns["mode"] != "pooled"].groupby(
        ["arm", "mode", "method", "clients"]
    ):
        for ref in ["primary", "cpu5"] if k[2] in TREES else ["primary"]:
            base = allruns[
                (allruns.arm == ref)
                & (allruns.method == (XGB if k[2] in TREES else MLP))
            ].set_index("seed")
            for r in g.itertuples():
                b = base.loc[r.seed]
                pairs.append(
                    dict(
                        zip(["arm", "mode", "method", "clients"], k),
                        reference=ref,
                        seed=r.seed,
                        speedup=b.seconds / r.seconds,
                        **{
                            i: getattr(r, i) - b[i]
                            for i in ["accuracy", "f1", "seconds", "recall"]
                        },
                    )
                )
    paired = pd.DataFrame(pairs)
    paired.to_csv(PUB / "paired.csv", index=False)
    summary(
        paired,
        ["arm", "mode", "method", "clients", "reference"],
        ["accuracy", "f1", "seconds", "recall", "speedup"],
    ).to_csv(PUB / "effects.csv", index=False)
    f = pd.read_parquet(FRAME)
    f = f[f.date.ge("2011-01-01")]
    y = f.scenario.to_numpy() > 0
    user = pd.factorize(f.user)[0]
    n = user.max() + 1
    w = (
        np.random.default_rng(2026)
        .multinomial(n, np.full(n, 1 / n), size=2000)
        .astype(float)
    )
    dist = {}
    for name, g in df[df["mode"] != "iid"].groupby("method"):
        values = []
        for r in g.itertuples():
            p = np.load(path(r)) >= r.threshold
            cm = np.bincount(4 * user + 2 * y + p, minlength=4 * n).reshape(n, 4)
            np.testing.assert_array_equal(cm.sum(0), [r.tn, r.fp, r.fn, r.tp])
            tn, fp, fn, tp = (w @ cm).T
            values.append(
                [(tn + tp) / (tn + fp + fn + tp), 2 * tp / (2 * tp + fp + fn)]
            )
        dist[name] = np.nanmean(values, axis=0)
    dist["Bagging minus Cyclic"] = dist[BAG] - dist[CYC]
    dist["Bagging minus centralized"] = dist[BAG] - dist[XGB]
    rows = []
    for name, v in dist.items():
        for m, x in zip(["accuracy", "f1"], v):
            l, h = np.nanpercentile(x, [2.5, 97.5])
            rows.append(
                {
                    "method": name,
                    "metric": m,
                    "accounts": n,
                    "replicates": len(x),
                    "low": l,
                    "high": h,
                }
            )
    pd.DataFrame(rows).to_csv(PUB / "accounts.csv", index=False)


if __name__ == "__main__":
    main()
