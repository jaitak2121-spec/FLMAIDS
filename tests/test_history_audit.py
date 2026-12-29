import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from src.application.audit import BASE
from src.application.core import DATA, SEEDS, matrix
from src.application.demo import MODES
from src.application.diagnostics import holds

OUT = Path("results/16_audit")


def test_local_feature_causality():
    f = pd.read_csv(DATA / "HR.csv", parse_dates=["date"])
    for kind, size in [("history_core", 76), ("history_relative", 99)]:
        x = matrix(f, kind)
        assert x.shape == (len(f), size) and np.isfinite(x).all()
        prefix = f.iloc[:500].drop(columns=["label", "department", "scenario"])
        np.testing.assert_array_equal(x[:500], matrix(prefix, kind))
        u = f.user.iloc[0]
        np.testing.assert_array_equal(
            x[f.user == u], matrix(f[f.user == u].reset_index(drop=True), kind)
        )
        with pytest.raises(ValueError):
            matrix(f.iloc[::-1], kind)


def test_carryover_distinguishes_benign_trigger():
    f = pd.DataFrame({"user": list("abacbc"), "label": [0, 1, 0, 0, 0, 1]})
    h = holds(f, np.array([0.7, 0.8, 0.15, 0.1, 0.48, 0.1]))
    assert h["first_benign"] == 1 and h["accounts"] == 2
    assert h["benign_direct"] == 1 and h["benign_carried"] == 2
    assert h["malicious_denied"] == 1 and h["carried_after_benign"] == 1


def test_history_choice_and_replication():
    lock = json.loads((OUT / "lock.json").read_text())
    v = pd.read_csv(OUT / "validation.csv")
    assert set(v.seed) == {211, 223} and set(v.seed).isdisjoint(SEEDS)
    for k, g in v.groupby("method"):
        assert (
            lock["prefix"][k]
            == g.groupby("features").objective.mean().idxmax()
            == "history_"
        )
    rep = pd.read_csv(OUT / "replication.csv")
    assert len(rep) == 20 and rep.population.eq(20260702).all()
    for folder, version in [(OUT, "history"), (BASE, "original")]:
        ref = pd.read_csv(folder / "detection.csv")
        assert (
            len(
                rep[rep.version == version].merge(
                    ref, on=["method", "seed", "model_digest", "cut"], validate="1:1"
                )
            )
            == 10
        )
    for d in (
        rep,
        pd.read_csv(OUT / "detection.csv"),
        pd.read_csv(OUT / "temporal.csv"),
    ):
        np.testing.assert_allclose(
            d.balanced_accuracy, (d.tp / (d.tp + d.fn) + d.tn / (d.tn + d.fp)) / 2
        )
        np.testing.assert_allclose(d.f1, 2 * d.tp / (2 * d.tp + d.fp + d.fn))
    for name in ["detection", "transport", "policy"]:
        with Image.open(OUT / (name + ".png")) as im:
            assert min(im.info["dpi"]) >= 299
            im.verify()
        assert (OUT / (name + ".pdf")).read_bytes().startswith(b"%PDF")


def test_policy_replay():
    h = pd.read_csv(OUT / "holds.csv")
    assert (h.benign_denied == h.benign_direct + h.benign_carried).all()
    for folder, version in [(BASE, "original"), (OUT, "history")]:
        s = pd.read_csv(folder / "security.csv")
        assert set(s["mode"]) == set(MODES) and s.verified.all()
        assert s.groupby("seed").transcript.nunique().eq(1).all()
        m = s.merge(
            h[h.version == version], on=["decisions_digest", "seed"], validate="m:1"
        )
        assert (
            len(m) == 21
            and m.decision4.eq(m.denied).all()
            and m.tier4.eq(m.direct).all()
        )
