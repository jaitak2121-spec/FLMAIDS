"""Read-only cross-check of public aggregates against private replay artifacts."""

import random
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd

from src.workloads.access import CACHE, FRAME, RULES, check, requests, trace
from src.workloads.transport import DEST, GEN, MODES, PRIVATE, SEEDS


def audit():
    original, lock = check()
    f = pd.read_parquet(FRAME)
    days = f[f.date.ge("2011-01-01")].reset_index(drop=True)
    q = requests(days)
    pd.testing.assert_frame_equal(
        q,
        pd.read_csv(PRIVATE / "requests.csv", parse_dates=["timestamp"]),
        check_dtype=False,
    )
    assert q.head(60).to_csv(index=False) == Path("synthetic/l1_sample.csv").read_text()
    assert (days.date < q.timestamp.dt.normalize()).all()
    mandatory = (~q.authenticated | (q.permission < q.sensitivity)).to_numpy()
    assert (mandatory & q.malicious).sum() == 268
    a = pd.read_csv(DEST / "l1.csv")
    t = pd.read_csv(DEST / "l2.csv")
    for seed in SEEDS:
        saved = np.load(PRIVATE / f"policy-{seed}.npz")
        p = np.load(CACHE / f"{seed}.npy")
        np.testing.assert_array_equal(saved["prediction"], p)
        r = lock.loc[seed]
        risk = trace(days.user, p, r.raw, r.alpha)
        np.testing.assert_array_equal(risk, saved["risk"])
        hit = risk >= r.cut
        assert (hit & days.scenario.gt(0)).sum() == original.loc[seed, "tp"]
        assert (hit & days.scenario.eq(0)).sum() == original.loc[seed, "fp"]
        for rule, bounds in RULES.items():
            tier = np.where(
                mandatory, 4, 1 + np.searchsorted(bounds, risk, side="right")
            )
            deny = (tier == 4) | ((tier == 3) & ~q.mfa_success)
            g = a[(a.seed == seed) & (a.rule == rule)]
            assert set(g["keys"]) == {"fixed", "adaptive"}
            for k, v in dict(
                false_denials=deny & q.authorized,
                malicious_denied=deny & q.malicious,
                unauthorized_grants=~deny & ~q.authorized,
                unnecessary_challenges=(tier == 3) & q.authorized,
                challenges_failed=(tier == 3) & deny,
                **{f"tier{i}": tier == i for i in range(1, 5)},
            ).items():
                assert g[k].eq(v.sum()).all(), (seed, k)
        digest = sha256()
        base = pd.read_csv(PRIVATE / f"{seed}-C.csv")
        rng = random.Random(GEN + seed)
        assert base.delay_ms.tolist() == [rng.choice([0, 1]) for _ in range(900)]
        for row in base.itertuples():
            assert row.payload == f"{row.component}-{row.round}-{row.client}"
            for ext, size in [("down", row.download_bytes), ("up", row.upload_bytes)]:
                blob = (PRIVATE / str(seed) / f"{row.payload}.{ext}").read_bytes()
                assert len(blob) == size
                digest.update(len(blob).to_bytes(8, "big") + blob)
        for mode in MODES:
            log = PRIVATE / f"{seed}-{mode}.csv"
            if seed == 17 and mode == "C":
                assert (
                    log.read_text().splitlines()[:86]
                    == Path("synthetic/l2_sample.csv").read_text().splitlines()
                )
            e = pd.read_csv(log)
            assert len(e) == 900 and e.seed.eq(seed).all() and e["mode"].eq(mode).all()
            cols = ["payload", "upload_bytes", "download_bytes", "delay_ms", "expired"]
            pd.testing.assert_frame_equal(base[cols], e[cols])
            assert e.expired.eq(e["round"] == 16).all()
            assert e.reconnect.eq((e["round"] > 1) & (e.status != "open")).all()
            assert e.loc[e.expired | e["round"].eq(1), "status"].eq("full").all()
            out = t[(t.seed == seed) & (t["mode"] == mode)].iloc[0]
            assert out.digest == digest.hexdigest()
            for k, v in {
                "wire_bytes": e.connection_bytes.sum(),
                "payload_bytes": e.upload_bytes.sum() + e.download_bytes.sum(),
                "reconnects": e.reconnect.sum(),
                "expired": e.expired.sum(),
                "full": (e.status == "full").sum(),
                "resumed": (e.status == "resumed").sum(),
                "full_ms": e[e.status == "full"].handshake_ms.mean(),
                "resumed_ms": e[e.status == "resumed"].handshake_ms.mean(),
                "mean_ms": e.exchange_ms.mean(),
                "p95_ms": e.exchange_ms.quantile(0.95),
                "local_ms": e[e.delay_ms == 0].exchange_ms.mean(),
                "delayed_ms": e[e.delay_ms == 1].exchange_ms.mean(),
            }.items():
                np.testing.assert_allclose(out[k], v, atol=1e-12, rtol=1e-12)
        print("Verified", seed, flush=True)


if __name__ == "__main__":
    audit()
