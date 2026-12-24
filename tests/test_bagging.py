import numpy as np
import pandas as pd

from src.unified.bagging import FEATURES, context_features


def test_history():
    frame = pd.DataFrame(
        {"date": pd.date_range("2010-01-01", periods=24), "user": ["a", "b"] * 12}
    )
    for name in FEATURES:
        frame[name] = np.arange(len(frame)) ** 2
    ctx = context_features(frame)
    for i, row in frame.iterrows():
        before = frame.iloc[:i]
        earlier = np.log1p(before[before.user == row.user][FEATURES].to_numpy())
        recent = earlier[-7:].mean(axis=0) if len(earlier) else np.zeros(16)
        prior = earlier.mean(axis=0) if len(earlier) else np.zeros(16)
        np.testing.assert_allclose(
            ctx[i, :16], np.log1p(row[FEATURES].to_numpy(float)) - prior, atol=1e-6
        )
        np.testing.assert_allclose(ctx[i, 16:], recent, atol=1e-6)
    frame.loc[frame.index >= 12, FEATURES] = 10000
    frame.loc[frame.user == "b", FEATURES] = 0
    frame["scenario"] = 1
    np.testing.assert_array_equal(ctx[:12:2], context_features(frame)[:12:2])


def test_parallel_aggregation(tmp_path):
    from concurrent.futures import ThreadPoolExecutor

    from flwr.app import ConfigRecord
    from flwr.supercore.task_identity import TaskIdentity

    from src.unified.bagging import (
        LocalGrid,
        Shard,
        decode,
        encode,
        fingerprint,
        get_strategy,
        parallel,
        tree,
    )
    from src.unified.learning import local

    TaskIdentity.run_id, TaskIdentity.node_id, TaskIdentity.task_id = 17, 0, 1
    cfg = {
        "method": "FedXgbBagging",
        "clients": 5,
        "weight": 5,
        "rate": 0.4,
        "depth": 5,
        "seed": 17,
    }
    grid = LocalGrid(5)
    strategy = get_strategy(cfg)
    shards = {}
    for node in range(1, 6):
        path = tmp_path / f"{node}.npz"
        x = np.random.default_rng(node).normal(size=(100, 16)).astype("float32")
        np.savez(path, x=x, y=(x[:, node] > 1).astype("int32"))
        shards[node] = Shard(node, path, fingerprint(path), len(x))
    params = encode(b"")
    with ThreadPoolExecutor(max_workers=5) as pool:
        for step in (1, 2):
            msgs = sorted(
                strategy.configure_train(step, params, ConfigRecord(), grid),
                key=lambda m: m.metadata.dst_node_id,
            )
            replies, _ = parallel(pool, msgs, shards, cfg)
            for m, reply in zip(msgs, replies):
                expected = local(m, shards[m.metadata.dst_node_id], cfg)
                assert decode(reply.content["arrays"]) == decode(
                    expected.content["arrays"]
                )
            params = strategy.aggregate_train(step, replies)[0]
            assert tree(decode(params)).num_boosted_rounds() == step * 5
