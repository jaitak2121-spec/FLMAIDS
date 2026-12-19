"""Replay prior claims without overwriting historical evidence."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score
from sklearn.preprocessing import StandardScaler

from src.aee.evaluate import verify
from src.evaluation.metrics import score
from src.unified import bagging_checks
from src.unified.bagging import (
    FEATURES,
    FRAME,
    augment,
    context,
    partition,
    threshold,
    tree,
)
from src.unified.diagnostics import recheck

PUB = Path("docs/validation")


def metrics(y, p, t, s):
    out = score(y, p, t)
    pred = p >= t
    out["balanced"] = balanced_accuracy_score(y, pred)
    out["fnr"] = 1 - out["recall"]
    for k in range(1, 4):
        out[f"recall{k}"] = pred[s == k].mean() if (s == k).any() else np.nan
    return out


def audit():
    f = pd.read_parquet(FRAME)
    assert f.date.is_monotonic_increasing and not f.duplicated(["user", "date"]).any()
    assert len(FEATURES) == 16 and not set(FEATURES) & {
        "user",
        "scenario",
        "department",
        "date",
    }
    a = np.log1p(f[FEATURES].to_numpy(float))
    hist = context(True)
    np.testing.assert_array_equal(hist[:246423], context())
    with TemporaryDirectory() as tmp, patch.object(bagging_checks, "PUBLIC", Path(tmp)):
        bagging_checks.main()
    for seed in (17, 29, 43):
        for mode in ["iid", "department"]:
            base = partition(seed, mode)
            with np.load(base / "0.npz") as z:
                scaler = StandardScaler().fit(a[z["idx"]])
            for name in ("0", "val", "test"):
                with np.load(base / f"{name}.npz") as z:
                    np.testing.assert_array_equal(
                        z["x"], scaler.transform(a[z["idx"]]).astype("f")
                    )
    for seed in [17, 29, 42]:
        folder = Path("results/org_aee") / str(seed)
        verify(folder, f)
        for name in ["train", "val", "test"]:
            with np.load(folder / f"{name}.npz") as z:
                if name == "train":
                    scaler = StandardScaler().fit(a[z["idx"]])
                np.testing.assert_array_equal(
                    z["x"][:, :16], scaler.transform(a[z["idx"]]).astype("f")
                )
                np.testing.assert_array_equal(z["x"][:, 16:], hist[z["idx"]])
    rows = []
    for file in ["parallel/runs", "parallel/references", "org_aee/runs"]:
        for r in pd.read_csv(
            f"docs/daily/{file}.csv", converters={"threshold": float}
        ).to_dict("records"):
            org = file.startswith("org")
            bag = file == "parallel/runs"
            seed, mode, n, m = r["seed"], r.get("mode", "org"), r["trees"], r["method"]
            if org:
                base = Path("results/org_aee") / str(seed)
                root = base / m
                saved = root / f"test-{n}.npz"
            else:
                base = partition(seed, "iid" if mode == "pooled" else mode)
                root = (
                    Path("results/parallel_bagging")
                    / (mode if bag else m)
                    / (str(seed) if bag else mode)
                    / (str(r["candidate"]) if bag else str(seed))
                )
                saved = root / f"predictions-{n}.npz"
            model = tree((root / f"{n}.ubj").read_bytes())
            assert model.num_boosted_rounds() == n
            for part in ["val", "test"]:
                path = base / f"{part}.npz"
                with np.load(path) as z:
                    x, y, s = z["x"], z["y"], z["scenario"]
                    np.testing.assert_array_equal(
                        y, f.scenario.to_numpy()[z["idx"]] > 0
                    )
                if not org and (not bag or r["candidate"] >= 6):
                    x = augment(path, x, hist)
                p = model.inplace_predict(x)
                if part == "val":
                    np.testing.assert_allclose(
                        threshold(y, p), r["threshold"], atol=1e-10, rtol=0
                    )
            if org or bag:
                with np.load(saved) as z:
                    for k, v in [("p", p), ("y", y), ("scenario", s)]:
                        np.testing.assert_array_equal(z[k], v)
            stats = metrics(y, p, r["threshold"], s)
            for k, v in stats.items():
                if k in r:
                    np.testing.assert_allclose(v, r[k], atol=1e-10)
            rows.append(
                dict(
                    source=file,
                    method=m,
                    mode=mode,
                    seed=seed,
                    trees=n,
                    benign_accuracy=1 - y.mean(),
                    **stats,
                )
            )
    pd.DataFrame(rows).to_csv(PUB / "verified.csv", index=False)
    print("Verified", len(rows), flush=True)


if __name__ == "__main__":
    audit()
    recheck()
