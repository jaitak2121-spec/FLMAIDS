"""Materialize only the fresh, wholly synthetic draws. No external data inputs."""

import hashlib
from pathlib import Path

import pandas as pd

from src.departments.generate import PROFILES, TEST, simulate
from src.investigation.search import FRESH


def run():
    dest = Path("synthetic/replications")
    rows = []
    for seed in FRESH:
        for site in PROFILES:
            path = dest / str(seed) / (site + ".csv.gz")
            path.parent.mkdir(parents=True, exist_ok=True)
            df = simulate(site, seed)
            if not path.exists():
                df.to_csv(
                    path,
                    index=False,
                    mode="x",
                    compression={"method": "gzip", "mtime": 0, "compresslevel": 6},
                )
            pd.testing.assert_frame_equal(
                pd.read_csv(path, parse_dates=["date", "timestamp"]),
                df,
                check_dtype=False,
            )
            t = df[df.date >= TEST]
            rows.append(
                [
                    seed,
                    site,
                    len(df),
                    len(t),
                    int(t.label.sum()),
                    hashlib.sha256(path.read_bytes()).hexdigest(),
                ]
            )
    frame = pd.DataFrame(
        rows,
        columns=["population", "site", "days", "test_days", "positive_test", "sha256"],
    )
    index = dest / "manifest.csv"
    if index.exists():
        pd.testing.assert_frame_equal(frame, pd.read_csv(index))
    else:
        frame.to_csv(index, index=False, mode="x")
    print(frame.groupby("population")[["days", "test_days", "positive_test"]].sum())


if __name__ == "__main__":
    run()
