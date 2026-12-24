"""Matched access replay on the simulator scores, independent of socket timing."""

from types import SimpleNamespace

import numpy as np
import pandas as pd

from src.team.models import D, R, load
from src.team.service import proxy, serve


def run():
    f, _, v, t, _ = load()
    m = pd.read_csv(D / "models.csv", converters={"threshold": float}).query(
        "rule=='F1'"
    )
    s = f.scenario.to_numpy()[t]
    y = (s > 0).astype(int)
    users = f.user[t].tolist()
    days = f.date[t].map(lambda a: a.toordinal()).tolist()
    states = proxy(f)[-len(y) :]
    rows = []
    for (model, seed), g in m.groupby(["model", "seed"]):
        split = g.set_index("score")
        raw = float(np.clip(split.loc["raw", "threshold"], 1e-8, 1))
        cut = split.loc["EWMA", "threshold"]
        p = np.load(R / str(seed) / (model + ".npz"))["p"]
        if model in ["Autoencoder", "BenignAE"]:
            p = np.clip(p / max(p[: v.sum()].max(), 1e-9), 0, 1)
        r = SimpleNamespace(seed=seed, alpha=0.25, raw=raw, cut=cut)
        obs = serve("E5", p[v.sum() :], users, days, states, r, y, s)
        rows.append(dict(model=model, **obs))
        print(model, seed, flush=True)
    pd.DataFrame(rows).to_csv(D / "model_access.csv", index=False)


if __name__ == "__main__":
    run()
