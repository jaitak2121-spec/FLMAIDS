import numpy as np
import pandas as pd
import pytest

from src.companies.experiment import features, load, nodes_for, owners
from src.companies.generate import FIRMS, REPLAY, simulate


def test_employers():
    files = load()
    d = pd.concat(files, ignore_index=True)
    assert d.user.nunique() == sum(profile[2] for profile in FIRMS.values())
    assert not d.duplicated(["user", "date"]).any()
    assert d.groupby(["company", "split"]).label.nunique().eq(2).all()
    assert (d.restricted_files <= d.file).all()
    assert (d.new_destinations <= d.external_messages).all()
    assert (d.external_messages <= d.email).all()
    assert (d.unmanaged_mounts <= d.Connect).all()
    assert not files[0].equals(simulate("Aster", REPLAY))


def test_no_hidden_inputs():
    f = simulate("Elm").iloc[:600]
    before = f.iloc[:400]
    for a, b, c in zip(
        features(f),
        features(before),
        features(before.assign(label=1, scenario=3, split="test", company="foo")),
        strict=True,
    ):
        np.testing.assert_array_equal(a[: len(before)], b)
        np.testing.assert_array_equal(b, c)


def test_shards():
    d = pd.concat(load(), ignore_index=True)
    t = d[d.split == "train"]
    for mixed in [True, False]:
        idx = owners(t, mixed)
        assert t.assign(idx=idx).groupby("user").idx.nunique().eq(1).all()
        assert t.groupby(idx).user.nunique().tolist() == [x[2] for x in FIRMS.values()]
        if not mixed:
            assert t.groupby(idx).company.nunique().eq(1).all()
    with pytest.raises(AssertionError):
        nodes_for(d, None, False)
