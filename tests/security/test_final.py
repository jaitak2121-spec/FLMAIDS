from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.team.final_stats import stats, summary

D = Path("docs/final")


def test_statistics_use_seed_differences():
    data = pd.DataFrame(
        {"seed": [1, 2, 2, 1], "group": ["A", "A", "B", "B"], "time": [2, 10, 11, 3]}
    )
    diff = stats(data, ["time"], [("B", "A")]).iloc[-1]
    assert diff.low == diff.high == 1 and diff.sd == 0
    with pytest.raises(ValueError):
        stats(data.iloc[:-1], ["time"], [("B", "A")])
    with pytest.raises(ValueError):
        summary(pd.Series([0.5]))


def test_transport_pairing():
    runs = pd.read_csv(D / "transport_seeds.csv")
    assert runs.identical.all()
    assert runs.trees.eq(120).all()
    assert runs.groupby("seed").size().eq(7).all()
    assert not runs.duplicated(["seed", "arm", "resume"]).any()
    for field in ["payload_bytes", "model_bytes"]:
        assert runs.groupby("seed")[field].nunique().eq(1).all()
    tls = runs.arm != "plain"
    assert runs.loc[tls, "full_n"].eq(5).all()
    assert runs.loc[tls, ["read_ns", "write_ns"]].gt(0).all().all()
    assert (runs.resumed_n == 115 * runs.resume).all()
    assert (
        runs[runs.resume]
        .groupby("seed")
        .arm.apply(set)
        .map(lambda x: x == {"A", "B"})
        .all()
    )


def test_access_preservation_and_balancing():
    model = pd.read_csv(D / "model_seeds.csv")
    np.testing.assert_allclose(model.balanced, (model.recall + 1 - model.fpr) / 2)
    assert (model.tp + model.fn).eq(244).all()
    assert (model.fp + model.tn).eq(83785).all()
    access = pd.read_csv(D / "access_seeds.csv")
    access = access[access.policy != "static"]
    keys = ["trees", "seed"]
    paired = access.groupby(keys)
    assert paired.size().eq(2).all()
    assert (
        paired[["fp", "tp", "benign_challenges", "tier4"]].nunique().eq(1).all().all()
    )
    for key in ["tp", "fp"]:
        pd.testing.assert_series_equal(
            paired[key].first(), model.set_index(keys)[key].sort_index()
        )
