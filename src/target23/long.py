"""Follow-up selected against validation only. Compare with the first validation lock."""

import numpy as np
import pandas as pd
import xgboost as xgb

from src.application.core import SEEDS, tree
from src.bulk.fit import ARMS, check, component, onset
from src.edition.study import choose, frames, metrics
from src.target23.run import OUT, TEST, VALID, features, rule, write

REPLICATIONS = [20320911, 20320912, 20320913]


def variants(p, users):
    # A past alert can only amplify current evidence, and only over two active days.
    s = pd.Series(p)
    g = s.groupby(np.asarray(users), sort=False)
    prior = np.maximum(g.shift(1, fill_value=0), 0.5 * g.shift(2, fill_value=0))
    return {
        "plain": p,
        "recent": p * (1 + 4 * prior.to_numpy()),
        "echo": np.maximum(p, np.sqrt(p * prior.to_numpy())),
    }


def run():
    check()
    ARMS["sequence900"] = ("sequence", 450, (3, 5), (5, 30), 0.032, False)
    nodes = []
    valid = []
    for name, f in frames():
        f = f[f.date < TEST]
        t = f.date < VALID
        x = features(f, "sequence")
        nodes.append((xgb.DMatrix(x[t], label=f.label[t], nthread=1), x[~t]))
        valid.append(f[~t])
    v = pd.concat(valid, ignore_index=True)
    y = v.label.to_numpy(int)
    base = (
        pd.read_csv(OUT / "synthetic_locked.csv")
        .query("arm=='original'")
        .set_index("seed")
    )
    rows = []
    costs = []
    models = {}
    for s in SEEDS:
        models[s] = []
        for j in range(2):
            raw, seconds, up, down = component(nodes, s, "sequence900", j)
            models[s].append(tree(raw))
            costs.append(
                {
                    "seed": s,
                    "component": j,
                    "train_s": seconds,
                    "upload_bytes": up,
                    "download_bytes": down,
                    "model_bytes": len(raw),
                }
            )
        p = np.mean(
            [
                m.inplace_predict(np.concatenate([a for _, a in nodes]))
                for m in models[s]
            ],
            axis=0,
        )
        for key, q in variants(p, v.user).items():
            for arm, c in [
                ("balanced", rule(y, q, 1)),
                ("limited", rule(y, q, base.loc[s, "fp"] / (y == 0).sum())),
                ("F1", choose(y, q, 1)),
            ]:
                rows.append(
                    dict(seed=s, variant=key, arm=arm, cut=c, **metrics(y, q, c))
                )
        print("900", s, flush=True)
    write(pd.DataFrame(costs), "long_costs")
    val = pd.DataFrame(rows)
    write(val, "long_validation")
    sel = []
    for arm, g in val.groupby("arm"):
        key = "f1" if arm == "F1" else "balanced"
        win = g.groupby("variant")[key].mean().idxmax()
        sel.append(g[g.variant == win])
    picks = pd.concat(sel)
    write(picks, "long_locked")
    print(picks.groupby(["arm", "variant"])[["balanced", "f1"]].mean(), flush=True)
    out = []
    for pop in [0, *REPLICATIONS]:
        parts = []
        xt = []
        for name, f in frames(pop):
            t = f.date >= TEST
            parts.append(f.assign(first=onset(f))[t])
            xt.append(features(f, "sequence")[t])
        z = pd.concat(parts, ignore_index=True)
        y = z.label.to_numpy(int)
        for s in SEEDS:
            p = np.mean(
                [m.inplace_predict(np.concatenate(xt)) for m in models[s]], axis=0
            )
            d = variants(p, z.user)
            for row in picks[picks.seed == s].itertuples():
                q = d[row.variant]
                out.append(
                    dict(
                        dataset="Synthetic" if pop == 0 else "Transfer",
                        population=pop,
                        seed=s,
                        arm=row.arm,
                        first_n=z["first"].sum(),
                        first_tp=((q >= row.cut) & z["first"]).sum(),
                        **metrics(y, q, row.cut),
                    )
                )
    write(pd.DataFrame(out), "long_runs")


if __name__ == "__main__":
    run()
