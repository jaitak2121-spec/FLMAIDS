"""Single paired validation gate. No test scoring or search over the gate."""

import json
from pathlib import Path

import pandas as pd

from src.application.core import BAG, CYC, GRID, clients, metrics, threshold, train
from src.application.core import OUT as DEST
from src.application.study import ensemble
from src.departments.generate import DATA, PROFILES, TEST, VALID


def run():
    if (DEST / "lock.json").exists():
        raise FileExistsError("Choose a new output directory")
    DEST.mkdir(parents=True, exist_ok=True)
    lock = json.loads(Path("results/16_audit/lock.json").read_text())
    starts = []
    for site in PROFILES:
        f = pd.read_csv(
            DATA / f"{site}.csv",
            usecols=["user", "date", "label"],
            parse_dates=["date"],
        )
        f = f[f.date < TEST]
        starts.extend(
            (f.label.eq(1) & f.groupby("user").label.shift().ne(1))[f.date >= VALID]
        )
    rows = []
    for method in [BAG, CYC]:
        ids = lock[method]
        for key in ["history_", "variation_history_"]:
            nodes = clients(key + GRID[ids[0]][0])
            assert all(set(n.windows) == {"validation"} for n in nodes)
            for seed in (211, 223):
                models = [train(nodes, method, i, seed)[0] for i in ids]
                y, p = ensemble(nodes, models, "validation")
                cut = threshold(y, p)
                rows.append(
                    dict(
                        method=method,
                        features=key,
                        seed=seed,
                        cut=cut,
                        starts=sum(starts),
                        start_recall=(p[starts] >= cut).mean(),
                        **metrics(y, p, cut),
                    )
                )
    df = pd.DataFrame(rows)
    means = df.groupby(["method", "features"])[
        ["f1", "balanced_accuracy", "start_recall"]
    ].mean()
    for method in [BAG, CYC]:
        delta = (
            means.loc[(method, "variation_history_")] - means.loc[(method, "history_")]
        )
        if (delta >= 0).all() and delta.f1 > 0:
            lock["prefix"][method] = "variation_history_"
    df["selected"] = [lock["prefix"][r.method] == r.features for r in df.itertuples()]
    freeze(df, lock, DEST)
    print(means, lock["prefix"])


def freeze(df, lock, dest):
    for method, g in df[df.selected].groupby("method"):
        lock["prefix"][method] = g.features.unique().item()
    assert set(df.method) == {BAG, CYC}
    df.to_csv(dest / "validation.csv", index=False, mode="x")
    (dest / "lock.json").write_text(json.dumps(lock, indent=2) + "\n")


if __name__ == "__main__":
    run()
