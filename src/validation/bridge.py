"""Independent protocol sensitivity. Keep scenario-stratified results separate."""

from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.aee import study
from src.validation.bench import (
    BAG,
    CYC,
    FEATURES,
    FRAME,
    PUB,
    context_features,
    metrics,
    threshold,
    tree,
)


def split(f):
    scenario = f.groupby("user").scenario.max()
    pool, test = train_test_split(
        scenario.index.to_numpy(), test_size=200, stratify=scenario, random_state=42
    )
    train, val = train_test_split(
        pool, test_size=100, stratify=scenario.loc[pool], random_state=42
    )
    return [f.user.isin(ids).to_numpy() for ids in (train, val, test)]


def risk(users, p, t):
    t = np.clip(t, 0.0001, 0.9999)
    calibrated = np.where(p <= t, 0.7 * p / t, 0.7 + 0.3 * (p - t) / (1 - t))
    smooth = (
        pd.Series(calibrated)
        .groupby(users)
        .transform(lambda x: x.ewm(alpha=0.25, adjust=False).mean())
    )
    return np.maximum(smooth.to_numpy(), calibrated).astype("f")


def main():
    f = pd.read_parquet(FRAME)
    train, v, test = split(f)
    node = (
        f.user.map(study.directory(Path.home() / "Downloads/r4.2.tar.bz2"))
        .fillna("7")
        .str[0]
        .astype(int)
        .to_numpy()
    )
    s = f.scenario.to_numpy()
    counts = []
    for i in range(1, 8):
        mask = train & (node == i)
        counts.append([i, f.user[mask].nunique(), mask.sum(), (s[mask] > 0).sum()])
    print(counts, [(m.sum(), (s[m] > 0).sum()) for m in (train, v, test)], flush=True)
    pd.DataFrame(counts, columns=["site", "users", "days", "positive"]).to_csv(
        PUB / "bridge_clients.csv", index=False
    )
    raw = np.log1p(f[FEATURES].to_numpy(float))
    x = np.column_stack(
        [(raw - raw[train].mean(0)) / raw[train].std(0), context_features(f)]
    ).astype("f")
    y = (s > 0).astype(int)
    rows = []
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        np.savez(folder / "val.npz", x=x[v], y=y[v])
        shards = {}
        for i in range(1, 8):
            m = train & (node == i)
            path = folder / f"site-{i}.npz"
            np.savez(path, x=x[m], y=y[m])
            shards[i] = study.Shard(i, path, study.fingerprint(path), m.sum())
        for name in (BAG, CYC):
            study.fit(folder, 42, name, shards)
        for name in (BAG, CYC):
            for n in (56, 210):
                model = tree((folder / name / f"{n}.ubj").read_bytes())
                a, b = model.inplace_predict(x[v]), model.inplace_predict(x[test])
                t = threshold(y[v], a)
                for kind, va, te in [
                    ("raw", a, b),
                    (
                        "ewma",
                        risk(f.user[v].to_numpy(), a, t),
                        risk(f.user[test].to_numpy(), b, t),
                    ),
                ]:
                    for rule, cut in [
                        ("f1", threshold(y[v], va)),
                        ("specificity97", np.quantile(va[y[v] == 0], 0.97)),
                    ]:
                        hits = f.user[test][(te >= cut) & (y[test] == 1)].nunique()
                        rows.append(
                            dict(
                                method=name,
                                trees=n,
                                score=kind,
                                rule=rule,
                                cutoff=cut,
                                insiders=hits,
                                **metrics(y[test], te, cut, s[test]),
                            )
                        )
    pd.DataFrame(rows).to_csv(PUB / "bridge.csv", index=False)


if __name__ == "__main__":
    main()
