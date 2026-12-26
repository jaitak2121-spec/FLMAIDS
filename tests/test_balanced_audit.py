import numpy as np
import pandas as pd


def test_balanced_audit():
    d = pd.read_csv("docs/blend/balanced_audit.csv")
    assert len(d) == 30 and not d.duplicated(["method", "rule", "seed"]).any()
    assert (d.tp + d.fn == 244).all() and (d.tn + d.fp == 83785).all()
    np.testing.assert_allclose(d.balanced, (d.tp / 244 + d.tn / 83785) / 2)
    np.testing.assert_allclose(d.f1, 2 * d.tp / (2 * d.tp + d.fp + d.fn))
    np.testing.assert_allclose(d.accuracy, (d.tp + d.tn) / 84029)
    np.testing.assert_allclose(d.precision, d.tp / (d.tp + d.fp))
    np.testing.assert_allclose(d.fpr, d.fp / 83785)
    assert d[d.rule == "Validation FPR cap"].validation_fpr.le(0.0005).all()
    locked = d[d.rule == "Locked F2"].set_index("seed")
    original = pd.read_csv("docs/security/target_test.csv").set_index("seed")
    for key in ["tp", "fp", "tn", "fn"]:
        pd.testing.assert_series_equal(locked[key], original[key])
    assert locked.balanced.gt(0.97).sum() == 9
    secondary = d[(d.method == "Blend") & (d.rule == "Validation FPR cap")]
    assert len(secondary) == 10 and secondary.balanced.gt(0.97).all()
    assert secondary.fpr.gt(0.0005).sum() == 4
