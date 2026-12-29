from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.application.core import DATA, matrix
from src.application.recovery import DAY, SessionGate

ROOT = Path("results/17_review")


@pytest.fixture
def setup():
    identity, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()

    def sign(challenge):
        return (
            identity.sign(challenge.message("identity-and-mfa")),
            admin.sign(challenge.message("review-and-entitlement")),
        ), challenge.issued

    return identity.public_key(), admin.public_key(), sign


@pytest.mark.parametrize("adaptive", [True, False])
def test_session_lifecycle(setup, adaptive):
    identity, admin, approve = setup
    with pytest.raises(ValueError):
        SessionGate(identity, identity)
    gate = SessionGate(identity, admin, adaptive)
    assert gate.request("a", 0, 1) == 1
    original = gate.sessions["a"][1]
    assert gate.request("a", 1, 4, approve) == 4
    assert "a" not in gate.sessions
    assert gate.request("a", DAY, 1, approve) == 4
    assert gate.request("a", DAY + 1, 1) == 4
    assert gate.request("a", DAY + 2, 2, approve) == 4
    assert gate.request("a", DAY + 3, 3, approve) == 4
    assert gate.request("a", DAY + 4, 1, approve) == 1
    fresh = gate.sessions["a"][1]
    assert fresh is not original and gate.restored == 1
    if adaptive:
        assert fresh.master_secret != original.master_secret
    with pytest.raises(PermissionError):
        gate.request("a", DAY + 4, 1, approve)
    assert gate.request("a", 8 * DAY + 4, 2) == 2
    assert gate.sessions["a"][1] is not fresh
    assert gate.request("a", 9 * DAY, 3) == 3
    assert "a" not in gate.sessions


def test_scope_timeout_and_replay(setup):
    identity, admin, approve = setup
    gate = SessionGate(identity, admin)
    gate.request("a", 0, 4)

    def timeout(req):
        raise TimeoutError

    invalid = [
        timeout,
        lambda req: None,
        lambda req: ((b"", approve(req)[0][1]), req.issued),
        lambda req: ((approve(req)[0][0], b""), req.issued),
        lambda req: (approve(req)[0], req.issued + 300),
        lambda req: (approve(req)[0], req.issued - 1),
    ]
    for change in [
        {"user": "b"},
        {"resource": "other"},
        {"incident": 2},
        {"nonce": "other"},
    ]:
        invalid.append(lambda req, change=change: approve(replace(req, **change)))
    for j, callback in enumerate(invalid):
        assert gate.request("a", DAY + j, 1, callback) == 4
        assert "a" in gate.blocked and not gate.sessions
    replies = []

    def save(req):
        replies.append(approve(req))
        return replies[-1]

    assert gate.request("a", 2 * DAY, 1, save) == 1
    gate.request("a", 3 * DAY, 4)
    assert gate.request("a", 4 * DAY, 1, lambda req: (replies[0][0], req.issued)) == 4

    def superseded(req):
        gate.request("a", 5 * DAY + 1, 4)
        return approve(req)

    assert gate.request("a", 5 * DAY, 1, superseded) == 4
    assert gate.blocked["a"] == 5 * DAY + 1


def test_variation_is_causal():
    f = pd.read_csv(DATA / "Finance.csv", parse_dates=["date"])
    for kind in ["variation_history_core", "variation_history_relative"]:
        x = matrix(f, kind)
        np.testing.assert_array_equal(
            x[:2000], matrix(f.iloc[:2000].drop(columns=["label", "scenario"]), kind)
        )
        assert np.isfinite(x).all()
    v = pd.read_csv(ROOT / "validation.csv")
    assert set(v.seed) == {211, 223}
    for _, g in v.groupby("method"):
        means = g.groupby("features")[
            ["f1", "balanced_accuracy", "start_recall"]
        ].mean()
        diff = means.loc["variation_history_"] - means.loc["history_"]
        chosen = "variation_history_" if diff.f1 > 0 and diff.min() >= 0 else "history_"
        assert g[g.selected].features.eq(chosen).all()


def test_comparison_rows_and_transport():
    for source, n, positive, negative in [
        ("cert.csv", 10, 244, 83785),
        ("detection.csv", 5, 154, 21940),
    ]:
        d = pd.read_csv(ROOT / source)
        assert len(d) == 2 * n and d.groupby("seed").method.nunique().eq(2).all()
        assert d.tp.add(d.fn).eq(positive).all() and d.tn.add(d.fp).eq(negative).all()
        np.testing.assert_allclose(d.f1, 2 * d.tp / (2 * d.tp + d.fp + d.fn))
        np.testing.assert_allclose(
            d.balanced if source == "cert.csv" else d.balanced_accuracy,
            (d.tp / positive + d.tn / negative) / 2,
        )
        if source == "cert.csv":
            assert d.trees.eq(900).all()
            saved = (
                pd.read_csv("docs/security/target_test.csv")
                .set_index("seed")
                .sort_index()
            )
            replay = d[d.method == "FedXgbBagging"].set_index("seed").sort_index()
            cols = ["tn", "fp", "tp", "fn", "balanced", "f1", "pr_auc", "roc_auc"]
            np.testing.assert_allclose(replay[cols], saved[cols], rtol=0, atol=1e-12)
        paired = pd.read_csv(ROOT / "paired.csv")
        g = paired[
            (paired.study == ("CERT" if n == 10 else "Clients"))
            & paired.metric.eq("f1")
        ].iloc[0]
        wide = d.pivot(index="seed", columns="method", values="f1")
        delta = wide.FedXgbBagging - wide.FedXgbCyclic
        np.testing.assert_allclose(
            [g.difference, g.sample_sd], [delta.mean(), delta.std()]
        )
    s = pd.read_csv(ROOT / "reviewed_security.csv")
    assert s.verified.all() and len(s) == 21
    assert (
        s.groupby("seed")[
            [
                "transcript",
                "decisions_digest",
                "baseline_decisions_digest",
                "payload_bytes",
            ]
        ]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    assert (s.wire_bytes - s.payload_bytes).eq(s.overhead_bytes).all()
    assert s[s["mode"] == "fresh"].full.eq(190).all()
    assert s[s["mode"] == "psk"].resumed.eq(185).all()
    assert s.baseline_restored.eq(0).all() and s.restored.gt(0).all()
    for cls, n in [("benign", 21940), ("malicious", 154)]:
        assert s["baseline_" + cls + "_direct"].eq(s[cls + "_direct"]).all()
        for prefix in ["baseline_", ""]:
            assert (
                sum(
                    s[prefix + cls + "_" + suffix]
                    for suffix in ["direct", "carried", "held", "released"]
                )
                .eq(n)
                .all()
            )


def test_final_graphs_tables_and_rates():
    from PIL import Image

    for fig in ["comparison", "curves", "recovery", "security"]:
        with Image.open(ROOT / (fig + ".png")) as image:
            assert min(image.info["dpi"]) >= 299
            image.verify()
        assert (ROOT / (fig + ".pdf")).read_bytes().startswith(b"%PDF")
    summary = pd.read_csv(ROOT / "summary.csv")
    tex = (ROOT / "tables.tex").read_text()
    assert (
        tex == (ROOT / "models.tex").read_text() + (ROOT / "security.tex").read_text()
    )
    for row in summary[summary.study.isin(["Clients", "CERT"])].itertuples():
        if row.metric in ("f1", "balanced_accuracy", "precision", "recall"):
            assert f"{100 * row.mean:.2f} $\\pm$ {100 * row.sample_sd:.2f}" in tex
    new = pd.read_csv(ROOT / "detection.csv")
    curves = pd.read_csv(ROOT / "curves.csv")
    for r in new.itertuples():
        for key, auc in [("PR", r.pr_auc), ("ROC", r.roc_auc)]:
            line = curves[
                (curves.curve == key)
                & (curves.seed == r.seed)
                & (curves.method == r.method)
            ]
            np.testing.assert_allclose(
                abs(np.trapezoid(line.y, line.x)), auc, atol=1e-10
            )
