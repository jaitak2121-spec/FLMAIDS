import numpy as np
import pandas as pd

from src.departments.benchmark import BAG, CYC, OUT, SEEDS, features, load
from src.departments.generate import DATA, FEATURES, PROFILES, simulate
from src.unified.daily import FEATURES as SHARED


def test_independent_clients_and_causal_features():
    assert FEATURES == SHARED
    seen = set()
    for dept in PROFILES:
        df = simulate(dept)
        assert df.to_csv(index=False) == (DATA / f"{dept}.csv").read_text()
        assert seen.isdisjoint(df.user)
        seen.update(df.user)
        assert df.label.eq(df.scenario.ne(0)).all()
        assert df.date.eq(df.timestamp.dt.normalize()).all()
        assert not df.duplicated(["date", "user"]).any()
        assert (df[FEATURES] >= 0).all().all()
        for col in FEATURES[:5]:
            assert (df[col + "_offhours"] <= df[col]).all()
        x = features(df)
        assert x.shape == (len(df), 48)
        changed = df.iloc[:1000].copy()
        changed["label"] = 1 - changed.label
        changed["scenario"] = 42
        changed["department"] = "changed"
        changed["timestamp"] = pd.NaT
        np.testing.assert_array_equal(features(changed), x[:1000])
        np.testing.assert_array_equal(x[~df.user.duplicated(), 32:], 0)


def test_local_budget_counts_and_report():
    shards, profile = load()
    pd.testing.assert_frame_equal(profile, pd.read_csv(OUT / "profile.csv"))
    assert profile.positive.between(1, profile.rows - 1).all()
    runs = pd.read_csv(OUT / "runs.csv")
    costs = pd.read_csv(OUT / "transfers.csv")
    sites = pd.read_csv(OUT / "by_department.csv")
    key = ["method", "seed"]
    assert len(costs) == 2400 and len(sites) == 100
    assert len(runs) == 20 and set(runs.method) == {BAG, CYC}
    for method in [BAG, CYC]:
        assert sorted(runs[runs.method == method].seed) == SEEDS
    for r in runs.itertuples():
        g = costs[(costs.method == r.method) & (costs.seed == r.seed)]
        assert g.step.nunique() == r.rounds == (24 if r.method == BAG else 120)
        assert (
            g.groupby("step").department.nunique().eq(5 if r.method == BAG else 1).all()
        )
        for name, shard in shards.items():
            local = g[g.department == name]
            assert local.visit.tolist() == list(range(1, 25))
            assert local.local_rows.eq(len(shard["train"][1])).all()
        assert (g.upload.sum(), g.download.sum()) == (r.upload_bytes, r.download_bytes)
        np.testing.assert_allclose(
            r.payload_mb, (g.upload.sum() + g.download.sum()) / 1e6
        )
    cols = ["tn", "fp", "fn", "tp"]
    pd.testing.assert_frame_equal(
        runs.set_index(key)[cols].sort_index(), sites.groupby(key)[cols].sum()
    )
    for d in (runs, sites):
        tp, fp, fn, tn = d.tp, d.fp, d.fn, d.tn
        np.testing.assert_allclose(d.f1, 2 * tp / (2 * tp + fp + fn))
        np.testing.assert_allclose(d.recall, tp / (tp + fn))
        np.testing.assert_allclose(d.precision, tp / (tp + fp))
        np.testing.assert_allclose(d.accuracy, (tp + tn) / (tp + tn + fp + fn))
        np.testing.assert_allclose(d.fpr, fp / (fp + tn))
        np.testing.assert_allclose(d.balanced_accuracy, (d.recall + 1 - d.fpr) / 2)
    for r in pd.read_csv(OUT / "summary.csv").itertuples():
        values = runs.loc[runs.method == r.method, r.metric]
        np.testing.assert_allclose([r.mean, r.sample_sd], [values.mean(), values.std()])
