"""Publication checks against saved counts and the five local input files."""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.application.core import DATA, SEEDS, matrix
from src.application.recovery import DAY, SessionGate
from src.departments.generate import PROFILES, TEST

ROOT = Path("results/18_release")


def read(file):
    return pd.read_csv(ROOT / (file + ".csv"))


def test_sustained():
    i, a = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    g = SessionGate(i.public_key(), a.public_key(), sustained=True)

    def approve(r):
        return (
            i.sign(r.message("identity-and-mfa")),
            a.sign(r.message("review-and-entitlement")),
        ), r.issued

    assert g.request("a", 0, 4) == 4
    assert g.request("a", DAY, 1, approve) == 4
    assert g.request("a", 2 * DAY, 2, approve) == 4
    assert g.request("a", 3 * DAY, 1, approve) == 4
    assert g.request("a", 4 * DAY - 1, 1, approve) == 4
    assert g.request("a", 4 * DAY, 1) == 4
    assert (
        g.request("a", 4 * DAY + 1, 1, lambda r: (approve(r)[0], r.issued + 300)) == 4
    )
    assert g.request("a", 4 * DAY + 2, 1, approve) == 1
    assert g.restored == 1
    with pytest.raises(PermissionError):
        g.request("a", 4 * DAY + 2, 1, approve)


@pytest.mark.parametrize("site", PROFILES)
def test_causal(site):
    f = pd.read_csv(DATA / f"{site}.csv", parse_dates=["date"])
    assert f.user.str.startswith(site + "-").all()
    prior = f[f.date < TEST]
    whole = matrix(f, "profile")
    assert whole.shape == (len(f), 111) and np.isfinite(whole).all()
    np.testing.assert_array_equal(
        whole[: len(prior)], matrix(prior.assign(label=0, scenario=0), "profile")
    )


def test_locks():
    lock = json.loads((ROOT / "lock.json").read_text())
    val = pd.concat([read("validation"), read("control_validation")])
    assert set(val.seed) == {211, 223} and val.groupby("method").size().eq(40).all()
    avg = val.groupby(["method", "kind", "a", "b"], as_index=False)[
        ["objective", "pr_auc"]
    ].mean()
    best = avg.sort_values(
        ["objective", "pr_auc", "kind", "a", "b"],
        ascending=[False, False, True, True, True],
    ).drop_duplicates("method")
    controls = read("control_lock").set_index("method")
    for r in best.itertuples():
        if r.method in controls.index:
            assert controls.loc[r.method, ["kind", "a", "b"]].tolist() == [
                r.kind,
                r.a,
                r.b,
            ]
        else:
            assert lock[r.method] == [r.a, r.b] and lock["kinds"][r.method] == r.kind
    assert (
        lock["security_method"] == best[best.method.isin(lock["kinds"])].iloc[0].method
    )


def test_metrics():
    keys = ["method", "seed"]
    fields = ["tn", "fp", "fn", "tp"]
    for file, n, pos in [
        ("cert", 84029, 244),
        ("detection", 22094, 154),
        ("controls", 22094, 154),
        ("replication", 22065, 164),
    ]:
        d = read(file)
        assert d[fields].sum(axis=1).eq(n).all() and (d.fn + d.tp).eq(pos).all()
        assert not d.duplicated(keys).any()
        if file != "cert":
            assert set(d.seed) == set(SEEDS)
        np.testing.assert_allclose((d.tp + d.tn) / n, d.accuracy)
        np.testing.assert_allclose(
            (1 + d.recall - d.fpr) / 2,
            d.balanced if file == "cert" else d.balanced_accuracy,
        )
        np.testing.assert_allclose(2 * d.tp / (2 * d.tp + d.fp + d.fn), d.f1)
    syn = read("detection").set_index(keys).sort_index()
    pd.testing.assert_frame_equal(
        syn[fields], read("departments").groupby(keys)[fields].sum()
    )
    for k in ["model_digest", "cut"]:
        pd.testing.assert_series_equal(
            syn[k], read("replication").set_index(keys).sort_index()[k]
        )
    pd.testing.assert_series_equal(
        syn.tp, read("scenarios").groupby(keys).caught.sum(), check_names=False
    )
    assert read("prefix").groupby(keys).trees.max().eq(240).all()
    for (m, s, k), g in read("curves").groupby(keys + ["curve"]):
        assert (
            abs(abs(np.trapezoid(g.y, g.x)) - syn.loc[(m, s), k.lower() + "_auc"])
            < 1e-10
        )


def test_application():
    sec = read("security")
    assert (
        len(sec) == 21
        and sec.verified.all()
        and sec.groupby("seed")["mode"].nunique().eq(7).all()
    )
    assert (
        sec.groupby("seed")[["decisions_digest", "payload_bytes", "transcript"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    for m, pair in {
        "fresh": [250, 0],
        "psk": [5, 245],
        "persistent": [5, 0],
        "recovery": [5, 20],
    }.items():
        assert sec.loc[sec["mode"] == m, ["full", "resumed"]].eq(pair).all().all()
    page = (ROOT / "dashboard.html").read_text()
    snap = json.loads(re.search(r"cut\}=(\{.*\});", page)[1])
    assert len(snap["history"]) == 48 and snap["history"][-1]["counts"] == [24] * 5
    assert (
        len(snap["sites"]) == 5
        and sum(r["wire"] for r in snap["sites"]) == snap["run"]["wire_bytes"]
    )
    for row in snap["sites"]:
        ref = (
            read("departments")
            .query('method=="FedXgbBagging" and seed==17')
            .set_index("site")
            .loc[row["site"]]
        )
        assert (
            row["tp"] == ref.tp
            and row["received"] == 2
            and row["alert"] == ref.tp + ref.fp
        )
    assert (
        snap["run"]["decisions_digest"]
        == read("recovery")
        .query('seed==17 and workflow=="missing"')
        .iloc[0]
        .decisions_digest
    )


def test_hybrid_rejects_repeated_update(tmp_path):
    from hashlib import sha256

    from src.security.base import HEADER
    from src.security.identity import generate
    from src.security.smoke import Context, pair

    generate(tmp_path, 1, ["H1"])
    server, client = pair(
        Context(tmp_path, "H1", "server"), Context(tmp_path, "H1", "client1")
    )
    try:
        client.send(b"delta")
        assert server.receive() == b"delta"
        client.write(
            HEADER.pack(server.run, 1, 1, 0, 5, sha256(b"delta").digest()) + b"delta"
        )
        with pytest.raises(ValueError):
            server.receive()
    finally:
        client.close()
        server.close()
