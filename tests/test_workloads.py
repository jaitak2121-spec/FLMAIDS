import numpy as np
import pandas as pd
import pytest

from src.security.access import Gate
from src.security.policy import trace
from src.workloads.access import enforce, requests
from src.workloads.transport import DEST, MODES, SEEDS


def test_oracle_and_causal_scores():
    days = pd.DataFrame(
        {"user": ["a", "b", "a"], "date": pd.date_range("2011-01-01", periods=3)}
    )
    a = requests(days)
    pd.testing.assert_frame_equal(a, requests(days))
    assert (a.timestamp.dt.normalize() > days.date).all()
    assert (
        a.authorized
        == (a.authenticated & (a.permission >= a.sensitivity) & ~a.malicious)
    ).all()
    risk = trace(days.user, [0.1, 0.2, 0.99], 0.3, 0.75)
    np.testing.assert_array_equal(risk[:2], trace(days.user[:2], [0.1, 0.2], 0.3, 0.75))


def test_enforcement():
    def run(risk, rule="lenient", permission=True, auth=True, passed=False):
        return enforce(Gate(), "e", "vault", 1, 1, permission, auth, passed, risk, rule)

    assert run(0.0) == (1, True)
    assert run(0.2) == (2, True)
    assert run(0.3, "strict") == (3, False)
    assert run(0.45, passed=True) == (3, True)
    assert run(0.55, "strict", passed=True) == (4, False)
    assert run(0.7) == run(0, permission=False) == run(0, auth=False) == (4, False)
    with pytest.raises(ValueError):
        run(float("nan"))
    g = Gate()
    for seq, risk in [(1, 0.9), (2, 0.0)]:
        assert enforce(g, "e", "vault", seq, 1, True, True, True, risk, "strict") == (
            4,
            False,
        )


def test_workload_results():
    t = pd.read_csv(DEST / "l2.csv")
    assert len(t) == 50 and not t.duplicated(["seed", "mode"]).any()
    assert sorted(t.seed.unique()) == SEEDS and set(t["mode"]) == set(MODES)
    assert t.groupby("seed")[["digest", "payload_bytes"]].nunique().eq(1).all().all()
    assert (t.wire_bytes - t.payload_bytes == t.overhead_bytes).all()
    assert t.expired.eq(30).all() and t.events.eq(900).all()
    assert (t.full + t.resumed + t.open_events == t.events).all()
    assert (t.resumed == 840 * t["mode"].isin(["C", "D-resume"])).all()
    assert (t.open_events == 840 * t["mode"].isin(["B", "D-persistent"])).all()
    assert t.resumed_ms.notna().equals(t.resumed.gt(0))
    a = pd.read_csv(DEST / "l1.csv")
    assert len(a) == 40 and not a.duplicated(["seed", "rule", "keys"]).any()
    assert (a.requests == a[["tier1", "tier2", "tier3", "tier4"]].sum(axis=1)).all()
    assert (a.malicious_denied + a.unauthorized_grants == a.malicious).all()
    assert (
        a.tier4 + a.challenges_failed
        == a.false_denials + a.unauthorized - a.unauthorized_grants
    ).all()
    assert (
        a.groupby(["seed", "rule"])[["false_denials", "malicious_denied", "tier3"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    d = pd.read_csv(DEST / "inference.csv")
    assert d.groupby("trees").seed.nunique().to_dict() == {90: 10, 900: 10}
    for size, ref in [
        (
            90,
            pd.read_csv("docs/paper/models.csv").query(
                "window=='full' and name=='Selected'"
            ),
        ),
        (900, pd.read_csv("docs/security/target_test.csv")),
    ]:
        for k in [
            "balanced",
            "precision",
            "recall",
            "f1",
            "pr_auc",
            "tp",
            "fp",
            "fn",
            "tn",
        ]:
            np.testing.assert_allclose(
                d[d.trees == size].set_index("seed")[k].sort_index(),
                ref.set_index("seed")[k].sort_index(),
                atol=1e-12,
                rtol=1e-10,
            )


def test_paired_publication():
    from scripts.two_layer import paired

    a = pd.read_csv(DEST / "l1.csv")
    t = pd.read_csv(DEST / "l2.csv")
    table = paired(a, t)
    pd.testing.assert_frame_equal(
        table, pd.read_csv(DEST / "paired.csv"), atol=1e-12, rtol=1e-12
    )
    assert table[~table.metric.str.endswith(("_ms", "_us"))].delta.eq(0).all()
    page = (DEST / "README.md").read_text()
    for row in table[table.metric.isin(["mean_us", "mean_ms"])].itertuples():
        assert f"| {row.static:.3f} | {row.adaptive:.3f} |" in page
    previous = ""
    for line in page.splitlines():
        if line.startswith("|") and previous.startswith("|"):
            assert line.count("|") == previous.count("|")
        previous = line
