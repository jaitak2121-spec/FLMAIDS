"""Trusted offline benchmark preparation. Only shards are opened during local fits."""

import csv
import io
import json
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import MinMaxScaler

from src.preprocessing.scan import verify

ROOT = Path("data/processed")


def insiders(path=Path("data/raw/answers.tar.bz2")):
    verify(path, "c0c96eaa06915e417504f932756f58d8")
    with tarfile.open(path) as archive:
        rows = csv.DictReader(
            io.TextIOWrapper(archive.extractfile("answers/insiders.csv"))
        )
        labels = {r["user"] for r in rows if r["dataset"] == "4.2"}
    if len(labels) != 70:
        raise ValueError("Incomplete key")
    return labels


def partition(y, n, mode, seed, alpha):
    if n < 2 or n > len(y) or alpha <= 0:
        raise ValueError("Invalid client settings")
    rng = np.random.default_rng(seed)
    groups = [[] for _ in range(n)]
    for label in (0, 1):
        ids = rng.permutation(np.flatnonzero(y == label))
        if mode == "iid":
            chunks = np.array_split(ids, n)
        elif mode == "skew":
            # Reserve a negative where possible to avoid empty shards.
            reserve = int(label == 0 and len(ids) >= n)
            sizes = reserve + rng.multinomial(
                len(ids) - reserve * n, rng.dirichlet(np.full(n, alpha))
            )
            chunks = np.split(ids, sizes.cumsum()[:-1])
        else:
            raise ValueError(mode)
        for group, chunk in zip(groups, chunks):
            group.extend(chunk)
    if not all(groups):
        raise ValueError("Empty shard. Reduce client count.")
    return [rng.permutation(g) for g in groups]


def prepare(cfg, seed, mode):
    labels = insiders()
    frame = (
        pd.DataFrame.from_dict(
            json.loads((ROOT / "features.json").read_text()), orient="index"
        )
        .fillna(0)
        .sort_index()
        .sort_index(axis=1)
    )
    if not labels.issubset(frame.index) or len(frame) != 1000:
        raise ValueError("Unexpected user coverage")
    y = frame.index.isin(labels).astype("int32")
    train, test = train_test_split(
        np.arange(len(y)), test_size=0.2, random_state=seed, stratify=y
    )
    scaler = MinMaxScaler().fit(frame.iloc[train])
    x = scaler.transform(frame).astype("float32")
    folder = ROOT / f"{seed}-{mode}"
    folder.mkdir(exist_ok=True)
    meta = {
        "features": list(frame),
        "minimum": scaler.data_min_.tolist(),
        "maximum": scaler.data_max_.tolist(),
        "seed": seed,
        "mode": mode,
        "alpha": cfg["alpha"],
        "shards": {},
    }

    def save(name, idx):
        np.savez(folder / f"{name}.npz", x=x[idx], y=y[idx])
        meta["shards"][name] = {
            "users": frame.index[idx].tolist(),
            "n": len(idx),
            "positive": int(y[idx].sum()),
        }

    save("test", test)
    save("central", train)
    for i, idx in enumerate(
        partition(y[train], cfg["clients"], mode, seed, cfg["alpha"]), 1
    ):
        save(str(i), train[idx])
    (folder / "manifest.json").write_text(json.dumps(meta, indent=2))
    return folder
