import numpy as np
import pandas as pd
import pytest
import xgboost as xgb

from src.paper.evaluate import locked
from src.paper.merge import merge_round
from src.paper.select import rank
from src.paper.stats import paired
from src.paper.study import GRID, SEEDS, P, cuts
from src.validation.bench import aggregate_bagging


def test_ordered_merge_matches_flower():
    mat = xgb.DMatrix(np.arange(80).reshape(40, 2), label=[0, 1] * 20, nthread=1)
    raw = bytes(
        xgb.train(
            {"objective": "binary:logistic", "nthread": 1, "base_score": 0.5}, mat, 1
        ).save_raw(raw_format="json")
    )
    previous = b""
    for _ in range(3):
        expected = previous
        for _ in range(5):
            expected = aggregate_bagging(expected, raw)
        previous = merge_round(previous, [raw] * 5)
        assert previous == expected
    with pytest.raises(ValueError):
        merge_round(raw, [previous])
    with pytest.raises(ValueError):
        merge_round(raw, [])


def test_lock_and_validation_only_ranking():
    lock = locked()
    assert set(lock["thresholds"]["Selected"]) == set(map(str, SEEDS))
    frame = pd.read_csv(P / "validation.csv")
    idx = pd.read_csv(P / "frontier.csv").idx.unique()
    result = rank(frame, SEEDS, idx).iloc[0]
    assert (
        result.practical and result.idx == lock["idx"] and result.rule == lock["rule"]
    )
    assert all(g["trees"] % 5 == 0 for g in GRID)
    assert len(set(SEEDS)) == 10


def test_causal_scoring():
    from src.security.policy import trace

    p = np.array([0.1, 0.6, 0.8, 0.55, 0.1, 0.9])
    y = np.array([0, 0, 1, 0, 0, 1])
    users = ["a", "a", "b", "c", "b", "a"]
    raw, risk, opts = cuts(y, p, users)
    assert {"F1", "F2", "bounded"} <= opts.keys()
    np.testing.assert_array_equal(trace(users[:4], p[:4], raw, 0.75), risk[:4])
    assert all(y[risk >= opts["bounded"]])
    assert paired(np.zeros(10)) == 1


def test_published_models():
    data = pd.read_csv(P / "models.csv")
    full = data[data.window == "full"]
    assert len(full) == 40 and not full.duplicated(["seed", "name"]).any()
    assert (full.tp + full.fn).eq(244).all() and (full.fp + full.tn).eq(83785).all()
    assert (full[full.name == "Cyclic"].rounds == 120).all()
    assert (
        full[full.name == "Selected"].rounds * 5 == locked()["selected"]["trees"]
    ).all()
    np.testing.assert_allclose(full.balanced, (full.recall + 1 - full.fpr) / 2)


def test_published_transport():
    data = pd.read_csv(P / "transport.csv")
    assert len(data) == 80 and not data.duplicated(["arm", "seed"]).any()
    assert (
        data.identical.all()
        and data.groupby("seed").payload_bytes.nunique().eq(1).all()
    )
    assert data.groupby("seed").balanced.nunique().eq(1).all()
    assert (data.resumed_n == 5 * (data.rounds - 1) * data.arm.isin(["A3", "B2"])).all()
    assert (
        data.loc[data.arm == "A1", "full_n"].sum()
        == 5 * data.loc[data.arm == "A1", "rounds"].sum()
    )
    a = pd.read_csv(P / "access.csv").query("policy!='static'")
    assert a.groupby("seed")[["tp", "fp", "challenges"]].nunique().eq(1).all().all()


def test_partition_counts():
    z = pd.read_csv(P / "clients.csv")
    assert z.groupby("seed").days.sum().eq(209182).all()
    assert z.groupby("seed").positives.sum().eq(565).all()
    assert z.groupby("seed").visit.nunique().eq(5).all()


def test_feature_subsets_preserve_chronological_prefix():
    from src.paper.study import features

    xs = [np.zeros((4, n)) for n in (48, 192, 92)]
    previous = features(xs)
    changed = [a.copy() for a in xs]
    for array in changed:
        array[-1, :] = 1
    for key, x in features(changed).items():
        np.testing.assert_array_equal(x[:-1], previous[key][:-1])


def test_frozen_scores_and_gate_match():
    from src.paper.study import H

    models = pd.read_csv(P / "models.csv").query("window=='full'")
    lock = locked()
    for row in models.itertuples():
        by_seed = lock["thresholds"][row.name][str(row.seed)]
        np.testing.assert_allclose(
            [row.raw, row.cut], [by_seed["raw"], by_seed["cut"]], atol=1e-14, rtol=0
        )
    selected = models.query("name == 'Selected'").set_index("seed")
    access = pd.read_csv(P / "access.csv")
    for policy in ["E5", "E6"]:
        replay = access[access.policy == policy].set_index("seed").sort_index()
        assert len(replay) == len(SEEDS)
        assert replay[["tier1", "tier2", "tier3", "tier4"]].sum(axis=1).eq(84029).all()
        pd.testing.assert_frame_equal(
            replay[["tp", "fp", "fn"]], selected.sort_index()[["tp", "fp", "fn"]]
        )
    rows = pd.read_csv(P / "transport.csv")
    assert (
        rows.groupby("seed")
        .arm.apply(set)
        .map(lambda arms: arms == set(H["arms"]))
        .all()
    )
    for key in ["accuracy", "balanced", "precision", "recall", "f1", "model_bytes"]:
        np.testing.assert_allclose(
            rows[key], rows.seed.map(selected[key]), rtol=0, atol=1e-14
        )
