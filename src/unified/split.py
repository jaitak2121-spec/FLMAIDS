"""Trusted offline simulation preparation. Keep manifests under ignored data/."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from src.unified.daily import FEATURES


@dataclass(frozen=True)
class Shard:
    node: int
    path: Path
    digest: str
    size: int

    def load(self, requested):
        if requested != self.node or fingerprint(self.path) != self.digest:
            raise ValueError("Wrong client or changed shard")
        with np.load(self.path) as z:
            if len(z["x"]) != self.size:
                raise ValueError("Shard row count mismatch")
            return z["x"], z["y"]


def fingerprint(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def assign(train, seed, mode, n):
    rng = np.random.default_rng(seed)
    if mode == "iid":
        users = rng.permutation(sorted(train.user.unique()))
        return {user: 1 + i % n for i, user in enumerate(users)}
    if mode != "department":
        raise ValueError(mode)
    # Shuffle whole departments independently of labels, keeping group counts balanced.
    if train.groupby("user").department.nunique().max() != 1:
        raise ValueError("Unstable department")
    groups = rng.permutation(sorted(train.department.unique()))
    by_group = {g: 1 + i % n for i, g in enumerate(groups)}
    return {
        u: by_group[d]
        for u, d in train[["user", "department"]]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    }


def prepare(frame, c, root, seed, mode):
    if frame.duplicated(["user", "date"]).any() or frame.isna().any().any():
        raise ValueError("Incomplete or duplicated days")
    if not frame.scenario.isin([0, 1, 2, 3]).all():
        raise ValueError("Unknown scenario")
    dates = pd.to_datetime(frame.date)
    train = dates < c["validation"]
    val = (dates >= c["validation"]) & (dates < c["test"])
    test = dates >= c["test"]
    if (
        not train.any()
        or not val.any()
        or not test.any()
        or not dates[train].max()
        < dates[val].min()
        <= dates[val].max()
        < dates[test].min()
    ):
        raise ValueError("Bad time boundaries")
    raw = np.log1p(frame[FEATURES].to_numpy(float))
    scaler = StandardScaler().fit(raw[train])
    x = scaler.transform(raw).astype("float32")
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite features")
    y = (frame.scenario.to_numpy() > 0).astype("int32")
    for name, mask in [("train", train), ("val", val), ("test", test)]:
        if len(np.unique(y[mask])) != 2:
            raise ValueError(f"{name} needs both classes")
    base = root / f"{seed}-{mode}"
    base.mkdir(parents=True, exist_ok=True)
    users = assign(frame[train], seed, mode, c["clients"])
    nodes = frame.user.map(users)
    info = {
        "seed": seed,
        "mode": mode,
        "features": FEATURES,
        "mean": scaler.mean_.tolist(),
        "scale": scaler.scale_.tolist(),
        "users": users,
        "shards": {},
    }
    shards = {}
    for node in range(c["clients"] + 1):
        mask = train if node == 0 else train & (nodes == node)
        path = base / f"{node}.npz"
        if not mask.any():
            raise ValueError("Empty client")
        np.savez(path, x=x[mask], y=y[mask], idx=np.flatnonzero(mask))
        shards[node] = Shard(node, path, fingerprint(path), int(mask.sum()))
        info["shards"][node] = {
            "rows": int(mask.sum()),
            "positive": int(y[mask].sum()),
            "sha256": shards[node].digest,
        }
    if sum(s.size for i, s in shards.items() if i) != shards[0].size:
        raise ValueError("Incomplete assignment")
    for name, mask in [("val", val), ("test", test)]:
        np.savez(
            base / f"{name}.npz",
            x=x[mask],
            y=y[mask],
            scenario=frame.scenario.to_numpy()[mask],
            idx=np.flatnonzero(mask),
        )
    (base / "manifest.json").write_text(json.dumps(info, indent=2))
    return base, shards, float(np.sqrt((1 - y[train].mean()) / y[train].mean()))
