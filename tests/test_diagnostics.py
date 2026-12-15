import numpy as np
import pandas as pd

from src.unified.diagnostics import PUBLIC, fixed_mix_f1, full_table, pairs
from src.unified.uncertainty import bootstrap


def test_base_rate_identity():
    df = pd.read_csv(PUBLIC / "runs.csv")
    prevalence = (df.tp + df.fn) / (df.tp + df.fn + df.tn + df.fp)
    np.testing.assert_allclose(fixed_mix_f1(df.recall, df.fpr, prevalence), df.f1)


def test_public_table_and_deltas():
    df = pd.read_csv(PUBLIC / "runs.csv")
    table = full_table(df)
    assert len(table) == 20
    assert table.training.eq("pooled").sum() == 4
    for _, r in table.iterrows():
        saved = pd.read_csv(PUBLIC / "summary.csv")
        comparison = saved.loc[
            (saved.method == r.method) & (saved["mode"] == r.training)
        ].iloc[0]
        for key, v in r.items():
            if key.endswith(("_sd", "_mean")):
                np.testing.assert_allclose(
                    v, comparison[key.replace("_sd", "_std")], atol=1e-12
                )
    assert pairs(df).groupby("mode").size().eq(3).all()


def test_bootstrap_preserves_pairing():
    counts = np.array([[[2, 0, 0], [2, 1, 3]], [[0, 0, 2], [1, 4, 3]]])
    np.testing.assert_equal(bootstrap(np.stack([counts, counts]), 500), [0, 0])
