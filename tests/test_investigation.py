"""Publication checks for the separate performance investigation."""

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from src.application.core import BAG, CYC, matrix
from src.departments.generate import PROFILES, simulate
from src.investigation.search import FRESH, OPTIONS, hashes, rank

ROOT = Path("results/20_investigation")


def read(name):
    return pd.read_csv(ROOT / (name + ".csv"))


def test_study_integrity():
    lock = json.loads((ROOT / "lock.json").read_text())
    assert lock["hashes"] == hashes()
    assert [tuple(x) for x in lock["options"]] == OPTIONS
    v = read("validation")
    assert len(v) == 180 and set(v.seed) == {211, 223}
    assert v.groupby(["method", "kind", "seed"]).size().eq(15).all()
    np.testing.assert_allclose(v.objective, (v.balanced_accuracy + v.f1) / 2)
    best = rank(v)
    assert lock["security_method"] == best.iloc[0].method
    for r in best.itertuples():
        assert lock[r.method] == [r.a, r.b] and lock["kinds"][r.method] == r.kind
    f = simulate("HR")
    x = matrix(f, "augmented")
    sub = f[f.date < "2025-09-01"].assign(scenario=0, label=0)
    np.testing.assert_array_equal(matrix(sub, "augmented"), x[: len(sub)])
    assert x.shape[1] == 162 and np.isfinite(x).all()


def test_final_counts_and_holdouts():
    keys = ["method", "seed"]
    d = read("detection").set_index(keys).sort_index()
    assert len(d) == 10 and d.index.is_unique
    assert d.loc[BAG].steps.eq(48).all() and d.loc[CYC].steps.eq(240).all()
    for k in ["tp", "fp", "tn", "fn"]:
        pd.testing.assert_series_equal(d[k], read("departments").groupby(keys)[k].sum())
    np.testing.assert_array_equal(read("errors").groupby(keys).caught.sum(), d.tp)
    np.testing.assert_array_equal(
        read("overlap").groupby(keys).alerts.sum(), d.tp + d.fp
    )
    for name in [
        "detection",
        "replication",
        "departments",
        "pooled",
        "validation",
        "cert",
    ]:
        f = read(name)
        np.testing.assert_allclose(f.f1, 2 * f.tp / (2 * f.tp + f.fp + f.fn))
        np.testing.assert_allclose(
            (1 + f.recall - f.fpr) / 2,
            f.balanced if name == "cert" else f.balanced_accuracy,
        )
    old = pd.read_csv("results/18_release/detection.csv").set_index(keys).sort_index()
    assert d.loc[BAG].model_digest.equals(old.loc[BAG].model_digest)
    fresh = read("replication")
    assert len(fresh) == 60 and set(fresh.population) == set(FRESH)
    for (version, _), g in fresh.groupby(["version", "population"]):
        ref = d if version == "new" else old
        pd.testing.assert_frame_equal(
            ref[["model_digest", "cut"]],
            g.set_index(keys).sort_index()[["model_digest", "cut"]],
        )


def test_areas_and_timing():
    for study, source, curve in [
        ("CERT", "cert", "cert_curves"),
        ("Clients", "detection", "curves"),
    ]:
        d = read(source).set_index(["method", "seed"])
        g = read(curve).groupby(["method", "seed", "curve"])
        assert len(g) == len(d) * 2
        for (m, seed, k), s in g:
            np.testing.assert_allclose(
                abs(np.trapezoid(s.y, s.x)),
                d.loc[(m, seed), k.lower() + "_auc"],
                atol=1e-10,
                rtol=0,
            )
        for m in (BAG, CYC):
            table = read("comparison")
            row = table[(table.study == study) & (table.method == m)].iloc[0]
            for k in [
                "train_s",
                "infer_ms",
                "peak_rss_mb",
                "f1",
                "precision",
                "recall",
            ]:
                np.testing.assert_allclose(row[k], d.loc[m, k].mean())
    frozen = pd.read_csv("results/18_release/cert.csv")
    cols = frozen.columns.difference(
        ["train_s", "infer_ms", "peak_rss_mb", "delta_rss_mb"]
    )
    pd.testing.assert_frame_equal(frozen[cols], read("cert")[cols], check_exact=True)


def test_security_and_application():
    s = read("security")
    assert len(s) == 21 and s.method.eq(BAG).all() and s.verified.all()
    assert (
        s.groupby("seed")[["decisions_digest", "transcript", "payload_bytes"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    for k, counts in [
        ("fresh", [250, 0]),
        ("psk", [5, 245]),
        ("recovery", [5, 20]),
        ("persistent", [5, 0]),
    ]:
        assert s.loc[s["mode"] == k, ["full", "resumed"]].eq(counts).all().all()
    snapshot = json.loads(
        re.search(r"cut\}=(\{.*\});", (ROOT / "dashboard.html").read_text())[1]
    )
    assert snapshot["history"][-1]["counts"] == [24] * 5
    assert {x["site"] for x in snapshot["sites"]} == set(PROFILES)
    for client in snapshot["sites"]:
        d = read("departments")
        r = d[(d.seed == 17) & (d.method == BAG) & (d.site == client["site"])].iloc[0]
        assert (
            client["received"] == 2
            and client["alert"] == r.tp + r.fp
            and client["tp"] == r.tp
        )
    assert (
        snapshot["run"]["decisions_digest"]
        == read("recovery")
        .query('seed==17 and workflow=="missing"')
        .iloc[0]
        .decisions_digest
    )
