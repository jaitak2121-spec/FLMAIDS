"""Verify the synthetic source and publish a label-free derived view."""

import os
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

from src.bulk.features import build
from src.bulk.fit import DATA, FEATURES, OUT, PROFILES, TEST, VALID, check, onset, xview
from src.departments.generate import simulate, split

EXPORT = Path(os.environ.get("BULK_VIEW", "synthetic/behavior_v2"))


def run():
    check()
    EXPORT.mkdir(parents=True, exist_ok=True)
    rows = []
    seen = set()
    manifest = []
    for name in PROFILES:
        f = pd.read_csv(DATA / f"{name}.csv", parse_dates=["date", "timestamp"])
        pd.testing.assert_frame_equal(f, simulate(name), check_exact=True)
        assert f.label.eq(f.scenario.gt(0)).all() and f.department.eq(name).all()
        assert not f.isna().any().any() and not f.duplicated(["user", "date"]).any()
        assert seen.isdisjoint(f.user)
        seen.update(f.user)
        assert f.timestamp.dt.normalize().eq(f.date).all()
        assert (f[FEATURES] >= 0).all().all()
        assert (f[FEATURES[5:10]].values <= f[FEATURES[:5]].values).all()
        x = xview(f, "combined")
        assert np.isfinite(x).all()
        for stamp in (VALID, "2025-10-01", TEST, "2025-11-18"):
            sub = f[f.date < stamp]
            np.testing.assert_array_equal(xview(sub, "combined"), x[: len(sub)])
        # Removing both ground-truth columns cannot change any model input.
        np.testing.assert_array_equal(
            xview(f.drop(columns=["label", "scenario"]), "combined"), x
        )
        peer, d = build(f)
        dest = EXPORT / (name + ".csv.gz")
        if dest.exists():
            raise FileExistsError(dest)
        pd.concat([f[["user", "date"]], d], axis=1).to_csv(
            dest,
            index=False,
            float_format="%.9g",
            compression={"method": "gzip", "mtime": 0},
        )
        disk = pd.read_csv(dest, parse_dates=["date"])
        pd.testing.assert_frame_equal(disk[["user", "date"]], f[["user", "date"]])
        np.testing.assert_array_equal(disk[d.columns].to_numpy("f"), d.to_numpy())
        manifest.append(
            {
                "site": name,
                "days": len(f),
                "raw": len(FEATURES),
                "original": x.shape[1] - d.shape[1],
                "peer": peer.shape[1],
                "compact": d.shape[1],
                "combined": x.shape[1],
                "sha256": sha256(dest.read_bytes()).hexdigest(),
            }
        )
        first = onset(f)
        for period, g in f.groupby(split(f.date)):
            rows.append(
                {
                    "site": name,
                    "period": period,
                    "n": len(g),
                    "users": g.user.nunique(),
                    "positive": g.label.sum(),
                    "onset": first.loc[g.index].sum(),
                    "prevalence": g.label.mean(),
                    "zero_missing": g.notna().all().all(),
                    "file": g.file.mean(),
                    "mounts": g.Connect.mean(),
                    "mail": g.email.mean(),
                    "late": g[FEATURES[5:10]].values.sum()
                    / g[FEATURES[:5]].values.sum(),
                }
            )
        print(name, "verified", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "audit.csv", index=False, mode="x")
    pd.DataFrame(manifest).to_csv(OUT / "views.csv", index=False, mode="x")


if __name__ == "__main__":
    run()
