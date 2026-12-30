import numpy as np
import pandas as pd
import pytest

from src.target23.long import variants
from src.target23.run import features, frames, metrics, rule


@pytest.mark.parametrize("kind", ["context", "profile", "sequence"])
def test_day_end_prefix_and_label_independence(kind):
    _, f = next(frames())
    f = f.iloc[:750].copy()
    head = f[f.date < f.date.iloc[500]]
    x = features(head, kind)
    assert np.isfinite(x).all()
    np.testing.assert_array_equal(x, features(f, kind)[: len(head)])
    np.testing.assert_array_equal(x, features(head.assign(label=0, scenario=0), kind))


def test_causal_scores():
    u = pd.Series(["A", "B", "A", "B", "A"])
    s = np.array([0.8, 0.1, 0.2, 0.1, 0.9])
    for name, arr in variants(s, u).items():
        np.testing.assert_array_equal(arr[:4], variants(s[:4], u[:4])[name])
        assert arr[1] == s[1]
        assert arr[2] >= s[2]


def test_validation_limit_and_ties():
    y = np.array([0, 1, 0, 0, 1, 1, 0])
    p = np.array([0.8, 0.95, 0.6, 0.6, 0.6, 0.8, 0.1])
    for cap in [0, 0.25, 1]:
        cut = rule(y, p, cap)
        m = metrics(y, p, cut)
        assert m["fpr"] <= cap
        others = [metrics(y, p, t) for t in np.unique(p)]
        assert m["balanced"] == max(x["balanced"] for x in others if x["fpr"] <= cap)
