import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score, f1_score, precision_score

from src.security.target import FEATURES, matrix, operating, persistence, pick


def test_prior_scores_are_account_local_and_causal():
    p = persistence(["a", "b", "a"], [0.8, 0.1, 0.1])
    np.testing.assert_allclose(p[:2], [0.8, 0.1])
    assert p[2] > 0.1
    np.testing.assert_array_equal(
        p, persistence(["a", "b", "a", "a"], [0.8, 0.1, 0.1, 1])[:3]
    )


def test_future_changes_do_not_rewrite_features():
    rng = np.random.default_rng(17)
    f = pd.DataFrame(rng.integers(0, 20, (150, len(FEATURES))), columns=FEATURES)
    f["user"] = ["a", "b"] * 75
    f["date"] = pd.date_range("2010-08-01", periods=150)
    expected = matrix(f.iloc[:120])
    np.testing.assert_array_equal(expected, matrix(f)[:120])
    mask = (f.user == "b") & (f.date >= "2010-11-01")
    f.loc[mask, FEATURES] = 100
    np.testing.assert_array_equal(expected[::2], matrix(f)[:120:2])


def test_validation_metrics_with_ties():
    y = np.array([0, 1, 1, 0, 1, 0])
    p = np.array([0.1, 0.5, 0.6, 0.5, 0.2, 0.1])
    t = pick(y, p, 1)
    m = operating(y, p, t)
    assert np.isclose(m["balanced"], balanced_accuracy_score(y, p >= t))
    assert np.isclose(m["precision"], precision_score(y, p >= t))
    assert np.isclose(m["f1"], max(f1_score(y, p >= a) for a in p))
