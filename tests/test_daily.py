import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

from src.unified.daily import FEATURES
from src.unified.learning import CENTRAL, METHODS, nova, predict, train
from src.unified.native import BIN, score_native, train_native
from src.unified.split import prepare


@pytest.fixture
def fixture_data():
    c = json.loads(Path("configs/daily.json").read_text())
    c.update(tree_budget=10, epochs=2, seed=17, batch=16, rate=0.05)
    rng = np.random.default_rng(8)
    d = pd.DataFrame(rng.poisson(2, size=(300, len(FEATURES))), columns=FEATURES)
    d["date"] = np.repeat(
        pd.to_datetime(["2010-10-01", "2010-12-01", "2011-02-01"]), 100
    )
    d["user"] = ["u" + str(i % 100) for i in range(len(d))]
    d["department"] = ["d" + str((i % 100) % 10) for i in range(len(d))]
    d["scenario"] = (d.file >= 4).astype(int)
    return c, d


@pytest.mark.parametrize("mode", ["iid", "department"])
def test_split(fixture_data, tmp_path, mode):
    c, d = fixture_data
    folder, shards, _ = prepare(d, c, tmp_path, 17, mode)
    ids = np.concatenate([np.load(s.path)["idx"] for i, s in shards.items() if i])
    assert sorted(ids) == list(range(100))
    assert list(np.load(folder / "val.npz")["idx"]) == list(range(100, 200))
    assert list(np.load(folder / "test.npz")["idx"]) == list(range(200, 300))
    users = json.loads((folder / "manifest.json").read_text())["users"]
    if mode == "department":
        assert d.user.map(users).groupby(d.department).nunique().max() == 1
    with pytest.raises(ValueError):
        shards[1].load(2)
    before = shards[0].load(0)[0]
    d.loc[100:, "logon"] = 100000
    _, after, _ = prepare(d, c, tmp_path, 17, mode)
    np.testing.assert_array_equal(before, after[0].load(0)[0])


def test_nova():
    w = {"w": torch.tensor([1.0])}
    updates = [{"w": torch.tensor([2.0])}, {"w": torch.tensor([7.0])}]
    assert nova(w, updates, [1, 3], [1, 3])["w"].item() == pytest.approx(
        1 + 2.5 * (0.25 + 1.5)
    )


@pytest.mark.parametrize("method", METHODS)
def test_locality(method, fixture_data, tmp_path, monkeypatch):
    torch.set_num_threads(1)
    c, d = fixture_data
    folder, shards, weight = prepare(d, c, tmp_path, 17, "iid")
    c.update(method=method, weight=weight)
    val = np.load(folder / "val.npz")["x"]
    seen = []
    klass = type(shards[1])
    original = klass.load

    def check(self, node):
        assert self.node == node and self.path == folder / f"{node}.npz"
        seen.append(node)
        return original(self, node)

    monkeypatch.setattr(klass, "load", check)
    subset = {i: s for i, s in shards.items() if (i == 0) == (method in CENTRAL)}
    for i in shards.keys() - subset.keys():
        shards[i].path.unlink()
    if method == "FedTree":
        if not (BIN / "DailyScore").exists():
            pytest.skip("Run bash scripts/build_daily.sh")
        history = train_native(tmp_path, c, subset, val, lambda p: {})
        p = score_native(tmp_path, val)[0]
    else:
        model, history = train(c, subset, len(FEATURES), lambda m: {})
        p = predict(model, val, method)
    assert p.shape == (100,) and np.isfinite(p).all()
    assert set(seen) == set(subset)
    assert (history[-1]["bytes"] == 0) == (method in CENTRAL)
    if method == "FedXgbCyclic":
        assert seen[:5] == seen[5:] and len(seen) == 10
