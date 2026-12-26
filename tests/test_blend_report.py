import numpy as np
import pandas as pd

from src.paper.blend import ARMS, DEST, SEEDS


def test_frozen_blend_results_and_matched_security():
    t = pd.read_csv(DEST / "transport.csv")
    a = pd.read_csv(DEST / "access.csv")
    d = pd.read_csv("docs/security/target_test.csv").set_index("seed")
    assert t.groupby("seed").arm.apply(set).map(lambda arms: arms == set(ARMS)).all()
    assert sorted(t.seed.unique()) == SEEDS
    assert len(t) == 40 and t.identical.all()
    assert t.rounds.eq(180).all() and t.resumed_n.sum() == 17400
    assert t.groupby("seed").payload_bytes.nunique().eq(1).all()
    assert len(a) == 20 and not a.duplicated(["seed", "policy"]).any()
    for k in ["tp", "fp", "fn"]:
        np.testing.assert_array_equal(a[k], a.seed.map(d[k]))
    assert (
        a.groupby("seed")[
            ["tier1", "tier2", "tier3", "tier4", "challenges", "benign_challenges"]
        ]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    assert (DEST / "comparison.pdf").read_bytes().startswith(b"%PDF")
