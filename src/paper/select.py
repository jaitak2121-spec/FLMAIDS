"""Screen, repeat and lock without loading any 2011 outcome."""

import json

import pandas as pd

from src.paper.study import BAG, CYC, GRID, SEEDS, XGB, H, P, R, batch


def read():
    return pd.concat(
        [
            pd.read_csv(p, converters={"raw": float, "cut": float})
            for p in sorted(R.glob("*-*-*.csv"))
        ],
        ignore_index=True,
    )


def rank(data, seeds, indices):
    x = data[(data.method == BAG) & data.seed.isin(seeds) & data.idx.isin(indices)]
    group = x.groupby(["idx", "rule"])
    stats = group.mean(numeric_only=True)[group.size() == len(seeds)].reset_index()
    base = stats.query("idx==0 and rule=='F1'").iloc[0]
    stats["eligible"] = (stats.precision >= H["precision_floor"]) & (
        stats.fpr <= H["fpr_limit"]
    )
    stats["practical"] = (
        stats.eligible
        & (stats.seconds <= base.seconds * H["max_relative_time"])
        & (stats.model_bytes <= base.model_bytes * H["max_relative_bytes"])
        & (stats.payload <= base.payload * H["max_relative_bytes"])
    )
    stats["quality"] = (stats.balanced + stats.f1) / 2
    stats["pareto"] = [
        not (
            (stats.quality >= r.quality)
            & (stats.seconds <= r.seconds)
            & (stats.model_bytes <= r.model_bytes)
            & (stats.payload <= r.payload)
            & (stats.rss_mb <= r.rss_mb)
            & (
                (stats.quality > r.quality)
                | (stats.seconds < r.seconds)
                | (stats.model_bytes < r.model_bytes)
                | (stats.payload < r.payload)
                | (stats.rss_mb < r.rss_mb)
            )
        ).any()
        for r in stats.itertuples()
    ]
    return stats.drop(columns=["seed"]).sort_values(
        ["practical", "eligible", "quality", "seconds"],
        ascending=[False, False, False, True],
    )


def run():
    first = SEEDS[: H["screen_seeds"]]
    assert len(read().query("idx==0 and rule=='F1'")) == 3 * len(SEEDS)
    batch([(BAG, i, s) for i in range(1, len(GRID)) for s in first])
    screen = rank(read(), first, range(len(GRID)))
    screen.to_csv(P / "screen.csv", index=False)
    finalists = [
        0,
        *screen[screen.idx != 0].idx.drop_duplicates().head(H["shortlist"]).tolist(),
    ]
    print("Repeat", finalists, flush=True)
    batch([(BAG, i, s) for i in finalists for s in SEEDS])
    data = read()
    data.to_csv(P / "validation.csv", index=False)
    table = rank(data, SEEDS, finalists)
    table.to_csv(P / "frontier.csv", index=False)
    row = table.iloc[0]
    assert row.practical
    idx = int(row.idx)
    lock = {
        "configuration": H,
        "idx": idx,
        "selected": GRID[idx],
        "rule": row.rule,
        "thresholds": {},
    }
    for label, method, i, rule in [
        ("Cyclic", CYC, 0, "F1"),
        ("Bagging", BAG, 0, "F1"),
        ("Central", XGB, 0, "F1"),
        ("Selected", BAG, idx, row.rule),
    ]:
        sub = data[(data.method == method) & (data.idx == i) & (data.rule == rule)]
        assert sorted(sub.seed) == SEEDS
        lock["thresholds"][label] = sub.set_index("seed")[["raw", "cut"]].to_dict(
            "index"
        )
    pd.concat([pd.read_csv(file) for file in sorted(R.glob("*-*-*.curve"))]).to_csv(
        P / "learning.csv", index=False
    )
    (P / "lock.json").write_text(json.dumps(lock, indent=2) + "\n")
    print("Locked", idx, row.rule, flush=True)


if __name__ == "__main__":
    run()
