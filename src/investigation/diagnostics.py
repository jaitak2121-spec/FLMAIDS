"""Post-lock diagnostics. The simulator replay never enters fitting or thresholding."""

from hashlib import sha256

import numpy as np
import pandas as pd
import xgboost as xgb

from src.application.core import DATA, OUT, clients, matrix, metrics, threshold, tree
from src.application.study import ensemble
from src.departments.generate import PROFILES, ROOT, TEST, simulate, split
from src.investigation.evaluate import digest, fit, validate, write
from src.investigation.search import OPTIONS, spec

GROUPS = [
    ("Today", 0, 16),
    ("Personal deviation", 16, 32),
    ("Prior seven", 32, 48),
    ("Load residual", 48, 55),
    ("Repeated load", 55, 76),
    ("Variability", 76, 89),
    ("Channel ratios", 89, 97),
    ("Joint activity", 97, 111),
]


def audit_only(site):
    # Reconstruct the third RNG stream AFTER verifying frozen test predictions.
    # The generator draws one benign activity type per row, even on incident days.
    f = simulate(site)
    obs = np.random.default_rng(
        np.random.SeedSequence([ROOT, list(PROFILES).index(site)]).spawn(3)[2]
    )
    bulk = obs.choice([0, 1, 2, 3], len(f), p=[0.972, 0.010, 0.010, 0.008]) > 0
    strength = obs.lognormal(-0.1, 0.55, len(f))
    selected = f.date >= TEST
    k = np.where(
        f.label.eq(0),
        np.where(bulk, "benign bulk", "benign ordinary"),
        np.where(
            strength < np.exp(-0.1), "incident below median", "incident above median"
        ),
    )
    return k[selected], f.label[selected].to_numpy()


def pooled(recipe, kind, seed):
    # Offline counterfactual. No pooled input goes to a federated worker.
    arrays = []
    for site in PROFILES:
        f = pd.read_csv(DATA / f"{site}.csv", parse_dates=["date"])
        arrays.append((matrix(f, kind), f.label.to_numpy(), split(f.date)))

    def part(which):
        return tuple(
            np.concatenate([row[i][row[2] == which] for row in arrays]) for i in (0, 1)
        )

    x, y = part("train")
    val, v = part("validation")
    test, t = part("test")
    dm = xgb.DMatrix(x, label=y, nthread=1)
    predictions = []
    for idx in recipe:
        depth, w, eta, _, _ = OPTIONS[idx]
        booster = xgb.train(
            {
                "tree_method": "hist",
                "nthread": 1,
                "seed": seed,
                "base_score": 0.5,
                "objective": "binary:logistic",
                "max_depth": depth,
                "eta": eta,
                "scale_pos_weight": w,
                "reg_lambda": 1,
                "subsample": 0.9,
                "colsample_bytree": 0.9,
            },
            dm,
            num_boost_round=120,
        )
        predictions.append(
            (booster.inplace_predict(val), booster.inplace_predict(test))
        )
    cut = threshold(v, np.mean([pair[0] for pair in predictions], axis=0))
    return dict(
        cut=cut, **metrics(t, np.mean([pair[1] for pair in predictions], axis=0), cut)
    )


def run():
    lock = validate()
    baseline = []
    risk = []
    importance = []
    for r in pd.read_csv(OUT / "detection.csv", converters={"cut": float}).itertuples():
        assert r.kind == "profile"
        nodes = clients(r.kind, True)
        raw, _ = fit(nodes, r.method, r.seed, lock, spec)
        assert digest(raw) == r.model_digest
        y, p = ensemble(nodes, raw, "test")
        assert sha256(p.tobytes()).hexdigest() == r.prediction_digest
        start = 0
        for n in nodes:
            labels, truth = audit_only(n.name)
            end = start + len(truth)
            np.testing.assert_array_equal(y[start:end], truth)
            for k in np.unique(labels):
                mask = labels == k
                risk.append(
                    [
                        r.method,
                        r.seed,
                        n.name,
                        k,
                        mask.sum(),
                        (p[start:end][mask] >= r.cut).sum(),
                    ]
                )
            start = end
        y, p = ensemble(nodes, raw, "validation")
        assert threshold(y, p) == r.cut
        original = metrics(y, p, r.cut)["pr_auc"]
        loaded = list(map(tree, raw))
        for group, lo, hi in GROUPS:
            for rep in range(3):
                rng = np.random.default_rng([r.seed, rep])
                scores = []
                for n in nodes:
                    z = n.windows["validation"][0].copy()
                    z[:, lo:hi] = z[rng.permutation(len(z)), lo:hi]
                    scores.append(
                        np.mean([m.inplace_predict(z) for m in loaded], axis=0)
                    )
                v = metrics(y, np.concatenate(scores), r.cut)["pr_auc"]
                importance.append(
                    [r.method, r.seed, group, rep, original, v, original - v]
                )
        baseline.append(
            dict(recipe=r.method, seed=r.seed, **pooled(lock[r.method], r.kind, r.seed))
        )
        print(r.method, r.seed, flush=True)
    write("pooled", baseline)
    write("overlap", risk, ["method", "seed", "site", "stratum", "days", "alerts"])
    write(
        "importance",
        importance,
        ["method", "seed", "group", "repeat", "pr_auc", "permuted", "drop"],
    )


if __name__ == "__main__":
    run()
