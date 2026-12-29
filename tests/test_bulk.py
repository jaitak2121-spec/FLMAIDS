import numpy as np
import pytest

from src.bulk.features import build
from src.bulk.fit import onset, xview
from src.bulk.select import decision
from src.departments.generate import simulate


def test_embargo_and_previous_days():
    f = simulate("HR").iloc[:500].copy()
    _p, x = build(f)
    assert x.shape == (500, 49)
    assert np.isfinite(x).all().all()
    j = 456
    z = f.copy()
    z.loc[j:, "file"] += 10000
    _, new = build(z)
    np.testing.assert_array_equal(x[:j], new[:j])
    day = f.date.iloc[j]
    same = f.date.eq(day) & (f.index != j)
    z = f.copy()
    z.loc[j, "file"] += 500
    np.testing.assert_array_equal(build(z)[1][same], x[same])
    z = f.copy()
    z[["label", "scenario"]] = 10
    np.testing.assert_array_equal(xview(f, "combined"), xview(z, "combined"))
    f.iloc[0, f.columns.get_loc("user")] = "IT-0010"
    with pytest.raises(ValueError):
        build(f)


def test_constrained_ties():
    p = np.array([0.1, 0.4, 0.4, 0.9, 0.9], dtype="f")
    y = np.array([0, 0, 1, 1, 0])
    assert decision(y, p, 0) > p.max()
    assert decision(y, p, 1) == p[-1]
    assert decision(y, p, 2) == p[2]


def test_active_day_definition():
    f = simulate("IT")
    g = f[f.user == f.user.iloc[0]].iloc[:6].copy()
    g["label"] = [1, 1, 0, 0, 1, 0]
    assert onset(g).tolist() == [True, False, False, False, True, False]
