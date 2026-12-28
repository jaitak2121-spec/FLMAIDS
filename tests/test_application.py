import json

import numpy as np
import pandas as pd
import pytest

from src.application.core import DATA, OUT, SEEDS, clients, matrix
from src.application.demo import MODES, execute, generate
from src.application.study import locked
from src.security.base import HEADER
from src.security.smoke import Context, pair


def test_locked_selection_and_locality():
    v = pd.read_csv(OUT / "validation.csv")
    assert len(v) == 32 and set(v.seed) == {211, 223} and set(v.seed).isdisjoint(SEEDS)
    scores = (
        v.groupby(["method", "ids"])[["f1", "balanced_accuracy", "average_precision"]]
        .mean()
        .reset_index()
    )
    scores["objective"] = (scores.f1 + scores.balanced_accuracy) / 2
    best = scores.sort_values(
        ["objective", "average_precision", "ids"], ascending=[False, False, True]
    ).drop_duplicates("method")
    assert locked()["security_method"] == best.iloc[0].method
    for r in best.itertuples():
        assert json.loads(r.ids) == locked()[r.method]
    for n in clients("relative"):
        assert set(n.windows) == {"validation"} and n.events.empty
        df = pd.read_csv(DATA / f"{n.name}.csv", parse_dates=["date"])
        train = df[df.date < "2025-09-01"]
        assert n.data.num_row() == len(train)
        np.testing.assert_array_equal(n.data.get_label(), train.label)
        x = matrix(df, "relative")
        np.testing.assert_array_equal(
            x[: len(train)], matrix(train.assign(label=0, scenario=0), "relative")
        )


def test_saved_metrics_and_parity():
    for file in ["controls", "matched", "detection", "temporal"]:
        d = pd.read_csv(OUT / f"{file}.csv")
        assert set(d.seed) == set(SEEDS) and not d.duplicated(["seed", "method"]).any()
        assert (d.tp + d.fn == 154).all() and (d.tn + d.fp == 21940).all()
        np.testing.assert_allclose(d.balanced_accuracy, (1 + d.recall - d.fpr) / 2)
        np.testing.assert_allclose(d.f1, 2 * d.tp / (2 * d.tp + d.fp + d.fn))
    sec = pd.read_csv(OUT / "security.csv")
    assert len(sec) == 21 and set(sec["mode"]) == set(MODES) and sec.verified.all()
    assert (
        sec.groupby("seed")[["payload_bytes", "transcript", "decisions_digest"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    assert (sec.wire_bytes - sec.payload_bytes == sec.overhead_bytes).all()
    assert sec.loc[sec["mode"] == "psk", "resumed"].eq(185).all()
    assert sec.loc[sec["mode"] == "fresh", "full"].eq(190).all()
    assert sec.loc[sec["mode"] == "persistent", "resumed"].eq(0).all()


def test_live_recovery(tmp_path):
    generate(tmp_path, 5, ["H1"])
    live = execute(tmp_path, "recovery", 17)
    assert live["verified"] and live["full"] == 5 and live["resumed"] == 15
    expected = (
        pd.read_csv(OUT / "security.csv").query("mode=='recovery' and seed==17").iloc[0]
    )
    assert live["transcript"] == expected.transcript


def test_hybrid_rejects_bad_frame(tmp_path):
    generate(tmp_path, 1, ["H1"])
    a, b = pair(Context(tmp_path, "H1", "server"), Context(tmp_path, "H1", "client1"))
    try:
        b.write(HEADER.pack(a.run, 1, 1, 0, 1, bytes(32)) + b"x")
        with pytest.raises(ValueError, match="transfer mismatch"):
            a.receive()
    finally:
        a.close()
        b.close()
