import functools
import json
import operator
from pathlib import Path

import numpy as np
import pytest
import torch

from src.evaluation.metrics import Recorder, score
from src.federated import simulation
from src.models.train import fit_mlp, network, tree
from src.partitioning.prepare import ROOT, partition


@pytest.mark.parametrize("mode", ["iid", "skew"])
def test_partition(mode):
    y = np.array([0] * 744 + [1] * 56)
    a = partition(y, 5, mode, 17, 0.6)
    assert sorted(np.concatenate(a)) == list(range(800))
    assert all(np.array_equal(x, z) for x, z in zip(a, partition(y, 5, mode, 17, 0.6)))
    counts = [y[i].sum() for i in a]
    assert np.ptp(counts) <= 1 if mode == "iid" else np.ptp(counts) > 1


def test_scores():
    s = score([0, 0, 1, 1], np.array([0.1, 0.2, 0.3, 0.8]), 0.5)
    assert s["recall"] == 0.5 and s["fpr"] == 0 and s["pr_auc"] == 1


@pytest.mark.parametrize("boost", [False, True])
def test_local_only(tmp_path, boost):
    torch.set_num_threads(1)
    c = json.loads(Path("configs/default.json").read_text())
    c.update(clients=2, rounds=4, seed=8, weight=1.0, epochs=1)
    rng = np.random.default_rng(0)
    for name, n in [("test", 8), ("1", 20), ("2", 40)]:
        np.savez(
            tmp_path / (name + ".npz"),
            x=rng.random((n, 2), dtype=np.float32),
            y=np.arange(n) % 2,
        )
    rec = Recorder(tmp_path, tmp_path / "out", c)
    torch.manual_seed(8)
    simulation.run(tmp_path, rec, c, boost)
    assert all(r["bytes"] > 0 for r in rec.rows)
    if boost:
        order = [r["clients"] for r in rec.rows]
        assert order[0] != order[1] and order[:2] == order[2:]
        prev = []
        for r in range(1, 5):
            model = tree((rec.out / f"{r}.ubj").read_bytes())
            assert model.num_boosted_rounds() == r * 2
            if r > 1:
                assert model.get_dump()[:-2] == prev
            prev = model.get_dump()
    else:
        torch.manual_seed(8)
        initial = network(2, c)
        models = []
        for node in ["1", "2"]:
            local = network(2, c)
            local.load_state_dict(initial.state_dict())
            with np.load(tmp_path / f"{node}.npz") as d:
                fit_mlp(local, d["x"], d["y"], c)
            models.append(local.state_dict())
        actual = torch.load(rec.out / "1.pt", weights_only=True)
        for key in actual:
            torch.testing.assert_close(
                actual[key], (models[0][key] + 2 * models[1][key]) / 3
            )


@pytest.mark.skipif(
    not (ROOT / "features.json").exists(), reason="local CERT integration"
)
def test_processed():
    from src.partitioning.prepare import insiders, prepare

    cfg = json.loads(Path("configs/default.json").read_text())
    for seed in cfg["seeds"]:
        for mode in ["iid", "skew"]:
            folder = prepare(cfg, seed, mode)
            meta = json.loads((folder / "manifest.json").read_text())
            shards = meta["shards"]
            ids = functools.reduce(
                operator.iadd, [shards[str(i)]["users"] for i in range(1, 6)], []
            )
            assert len(set(ids)) == len(ids) == 800
            assert not set(ids).intersection(shards["test"]["users"])
            assert len(insiders().intersection(shards["test"]["users"])) == 14
            assert not {"user", "scenario", "label", "id"}.intersection(
                meta["features"]
            )
            assert len(meta["features"]) == 16
