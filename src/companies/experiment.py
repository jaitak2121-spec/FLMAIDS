"""Paired tests of partitioning and telemetry. Model budget held constant."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

from src.application.core import BAG, SEEDS, Department, matrix, train, tree
from src.bulk.fit import onset
from src.companies.generate import DATA, EXTRA, FIRMS, REPLAY, simulate
from src.departments.generate import FEATURES, TEST, VALID, split
from src.edition.study import choose, metrics
from src.investigation.search import spec
from src.target23.run import rule

OUT = Path("results/24_companies")


def features(f):
    basic = matrix(f[["date", "user", *FEATURES]], "profile")
    z = f[EXTRA].astype(float).copy()
    for k, den in [
        ("restricted_files", "file"),
        ("external_messages", "email"),
        ("new_destinations", "external_messages"),
        ("unmanaged_mounts", "Connect"),
    ]:
        z[k + "_share"] = f[k] / (1 + f[den])
    prior = (z.groupby(f.user).cumsum() - z).div(
        f.groupby("user").cumcount().clip(lower=1), axis=0
    )
    return basic, np.column_stack([basic, z, z - prior]).astype("f")


def load(replica=False):
    rows = []
    for firm in FIRMS:
        if replica:
            f = simulate(firm, REPLAY)
        else:
            f = pd.read_csv(DATA / f"{firm}.csv", parse_dates=["date"])
            pd.testing.assert_frame_equal(f, simulate(firm), check_dtype=False)
        assert f.company.eq(firm).all() and f.user.str.startswith(firm + "-").all()
        assert f.label.eq(f.scenario.gt(0)).all() and (f.split == split(f.date)).all()
        rows.append(f)
    return rows


def owners(f, mixed):
    names = list(FIRMS)
    if not mixed:
        return f.company.map(names.index).to_numpy()
    # Counterfactual only, random whole users, same client headcounts.
    users = np.asarray(f.user.unique()).copy()
    np.random.default_rng(240603).shuffle(users)
    assignments = dict(
        zip(users, np.repeat(np.arange(5), [FIRMS[k][2] for k in names]), strict=True)
    )
    return f.user.map(assignments).to_numpy()


def nodes_for(f, x, mixed):
    assert f.date.lt(VALID).all()
    assigned = owners(f, mixed)
    assert set(assigned) == set(range(5))
    clients = []
    for i, firm in enumerate(FIRMS):
        mask = assigned == i
        assert mixed or f.company[mask].eq(firm).all()
        node = Department.__new__(Department)
        node.name = f"mock{i}" if mixed else firm
        node.data = xgb.DMatrix(x[mask], label=f.label[mask], nthread=1)
        clients.append(node)
    assert sum(c.data.num_row() for c in clients) == len(f)
    return clients


def score(pair, x):
    return np.mean([tree(raw).inplace_predict(x) for raw in pair], axis=0)


def run(out):
    out.mkdir(parents=True, exist_ok=False)
    frames = load()
    dev = [f[f.date < TEST] for f in frames]
    d = pd.concat(dev, ignore_index=True)
    tr = d.date.lt(VALID).to_numpy()
    y = d.label[~tr].to_numpy(int)
    blocks = [features(f) for f in dev]
    locked = []
    costs = []
    models = {}
    for j, view in enumerate(["counts", "context"]):
        x = np.concatenate([b[j] for b in blocks])
        for mixed in [False, True]:
            group = "mixed" if mixed else "company"
            nodes = nodes_for(d[tr], x[tr], mixed)
            for s in SEEDS:
                info = {"view": view, "partition": group, "seed": s}
                pair = []
                for i in [0, 1]:
                    raw, c = train(nodes, BAG, i, s, settings=spec(BAG, i))
                    pair.append(raw)
                    costs.append(dict(**info, component=i, **c))
                models[view, group, s] = pair
                p = score(pair, x[~tr])
                for objective, cut in [("F1", choose(y, p, 1)), ("BA", rule(y, p, 1))]:
                    locked.append(
                        dict(**info, objective=objective, cut=cut, **metrics(y, p, cut))
                    )
            print(view, group, "complete", flush=True)
    locks = pd.DataFrame(locked)
    locks.to_csv(out / "validation_lock.csv", index=False)
    pd.DataFrame(costs).to_csv(out / "components.csv", index=False)
    runs = []
    local = []
    for replica in [False, True]:
        files = load(True) if replica else frames
        xt = [[], []]
        events = []
        for i, f in enumerate(files):
            t = f.date.ge(TEST)
            for j, arr in enumerate(features(f)):
                if not replica:
                    np.testing.assert_array_equal(arr[~t], blocks[i][j])
                xt[j].append(arr[t])
            events.append(f.assign(first=onset(f)).loc[t])
        test = pd.concat(events, ignore_index=True)
        y = test.label.to_numpy(int)
        for (view, group, s), pair in models.items():
            p = score(pair, np.concatenate(xt[int(view == "context")]))
            choices = locks[
                (locks["view"] == view) & (locks.partition == group) & (locks.seed == s)
            ]
            for row in choices.itertuples():
                info = {
                    "cohort": "replica" if replica else "primary",
                    "view": view,
                    "partition": group,
                    "seed": s,
                    "objective": row.objective,
                }
                runs.append(
                    dict(
                        **info,
                        **metrics(y, p, row.cut),
                        first_tp=((p >= row.cut) & test["first"]).sum(),
                        first_n=test["first"].sum(),
                    )
                )
                for firm, idx in test.groupby("company").groups.items():
                    local.append(
                        dict(**info, company=firm, **metrics(y[idx], p[idx], row.cut))
                    )
    pd.DataFrame(runs).to_csv(out / "runs.csv", index=False)
    pd.DataFrame(local).to_csv(out / "by_company.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=OUT)
    run(parser.parse_args().out)
