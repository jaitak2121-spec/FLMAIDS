"""Guard the holdout boundary and the published presentation."""

import numpy as np
import pandas as pd

from scripts.verify_release import verify_markdown, verify_metrics
from src.application.validation_check import supported_score


def test_support_is_local_and_causal():
    users = pd.Series(["one", "two", "one", "one", "two"])
    p = np.array([0.81, 0.01, 0.25, 0.16, 0.25])
    result = supported_score(users, p)
    np.testing.assert_allclose(result, [0.81, 0.01, 0.45, 0.2, 0.25])
    for end in range(1, len(p)):
        np.testing.assert_allclose(result[:end], supported_score(users[:end], p[:end]))


def test_validation_windows():
    x = pd.read_csv("results/19_verification/validation_only.csv")
    assert set(x.seed) == {211, 223}
    assert len(x) == 8 and not x.duplicated(["method", "seed", "rule"]).any()
    assert x.sep_n.eq(11223).all() and x.sep_pos.eq(89).all()
    assert x.oct_n.eq(11661).all() and (x.tp + x.fn).eq(90).all()
    assert (x.tn + x.fp + x.tp + x.fn).eq(x.oct_n).all()
    np.testing.assert_allclose(x.f1, 2 * x.tp / (2 * x.tp + x.fp + x.fn))


def test_release_numbers():
    verify_metrics()
    verify_markdown()
