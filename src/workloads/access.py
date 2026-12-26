"""Synthetic request policy evaluation. The decision function never sees the oracle."""

import random
from time import perf_counter_ns

import numpy as np
import pandas as pd

from src.paper.blend import CACHE, check
from src.security.access import Gate
from src.security.policy import trace
from src.security.target import CONFIGS, FRAME, PLUS, SEEDS, matrix, metadata
from src.workloads.transport import DEST, GEN, PRIVATE, checkpoints

RULES = {"lenient": (0.20, 0.45, 0.70), "strict": (0.10, 0.30, 0.55)}
BODY = bytes(4096)


def requests(days):
    rng = np.random.default_rng(GEN)
    employees = pd.factorize(days.user)[0]
    n = len(days)
    roles = rng.integers(1, 4, employees.max() + 1)[employees]
    sensitivity = rng.choice([1, 2, 3], n, p=[0.65, 0.25, 0.10])
    authenticated = rng.random(n) < 0.98
    abuse = rng.random(n) < 0.02
    passed = rng.random(n) < np.where(abuse, 0.25, 0.99)
    return pd.DataFrame(
        {
            "employee": np.char.add("E", employees.astype(str)),
            "timestamp": days.date.to_numpy() + pd.Timedelta(hours=33),
            "resource": np.array(["portal", "case", "vault"])[sensitivity - 1],
            "sensitivity": sensitivity,
            "permission": roles,
            "authenticated": authenticated,
            "mfa_success": passed,
            "malicious": abuse,
            "authorized": (roles >= sensitivity) & authenticated & ~abuse,
        }
    )


def enforce(
    gate, employee, resource, seq, day, permitted, authenticated, passed, risk, rule
):
    if not 0 <= risk <= 1:
        raise ValueError("Invalid risk")
    if not authenticated or not permitted or employee in gate.revoked:
        gate.revoke(employee)
        return 4, False
    level = 1 + sum(risk >= cut for cut in RULES[rule])
    if level == 3 and passed:
        gate.mock_approval(employee, resource, seq, day)
    clear = gate.request(employee, resource, seq, day, level, BODY)
    if clear is not None and clear != BODY:
        raise ValueError("Corrupt resource")
    return level, clear is not None


def replay(events, risk, rule, adaptive):
    gate = Gate(bits=256, fixed=not adaptive)
    results = []
    revoked_at = {}
    last = None
    for seq, (e, v) in enumerate(zip(events, risk, strict=True), 1):
        if last is not None and e.timestamp < last:
            raise ValueError("Nonmonotonic workload")
        last = e.timestamp
        day = e.timestamp.toordinal()
        # Simulated administrator restores revoked accounts before the next day.
        if e.employee in gate.revoked and revoked_at[e.employee] < day:
            gate.reinstate(e.employee)
        start = perf_counter_ns()
        tier, grant = enforce(
            gate,
            e.employee,
            e.resource,
            seq,
            day,
            e.permission >= e.sensitivity,
            e.authenticated,
            e.mfa_success,
            v,
            rule,
        )
        elapsed = (perf_counter_ns() - start) / 1000
        if tier == 4:
            revoked_at[e.employee] = day
        results.append((tier, grant, elapsed))
    return np.array(results).T


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    PRIVATE.mkdir(parents=True, exist_ok=True)
    ref, lock = check()
    f = pd.read_parquet(FRAME)
    assert f.date.is_monotonic_increasing and not f.duplicated(["user", "date"]).any()
    t = f.date.ge("2011-01-01").to_numpy()
    days = f[t].reset_index(drop=True)
    frame = requests(days)
    assert (frame.timestamp.dt.normalize() > days.date).all()
    frame.to_csv(PRIVATE / "requests.csv", index=False)
    frame.head(60).to_csv("synthetic/l1_sample.csv", index=False)
    events = list(
        frame.drop(columns=["authorized", "malicious"]).itertuples(index=False)
    )
    full = matrix(f)
    x = full[t]
    extra = metadata(f, full)[t]
    matrices = [x[:, :48].copy()] + [x] * len(CONFIGS) + [extra] * len(PLUS)
    y = days.scenario.gt(0).to_numpy()
    auth = frame.authorized.to_numpy()
    abuse = frame.malicious.to_numpy()
    rows = []
    for seed in SEEDS:
        models = checkpoints(seed)
        start = perf_counter_ns()
        p = np.mean(
            [
                model.inplace_predict(data)
                for model, data in zip(models, matrices, strict=True)
            ],
            axis=0,
        )
        infer_ms = (perf_counter_ns() - start) / 1e6
        np.testing.assert_array_equal(p, np.load(CACHE / f"{seed}.npy"))
        r = lock.loc[seed]
        risk = trace(days.user, p, r.raw, r.alpha)
        assert ((risk >= r.cut) & y).sum() == ref.loc[seed, "tp"]
        assert ((risk >= r.cut) & ~y).sum() == ref.loc[seed, "fp"]
        np.savez(PRIVATE / f"policy-{seed}.npz", prediction=p, risk=risk)
        for rule in RULES:
            prev = None
            order = [True, False]
            random.Random(GEN + seed).shuffle(order)
            for adaptive in order:
                levels, allowed, us = replay(events, risk, rule, adaptive)
                if prev is not None:
                    np.testing.assert_array_equal(prev, [levels, allowed])
                prev = [levels, allowed]
                denied = allowed == 0
                assert not (
                    (~frame.authenticated | (frame.permission < frame.sensitivity))
                    & ~denied
                ).any()
                rows.append(
                    dict(
                        seed=seed,
                        rule=rule,
                        keys="adaptive" if adaptive else "fixed",
                        requests=len(frame),
                        authorized=auth.sum(),
                        malicious=abuse.sum(),
                        unauthorized=(~auth).sum(),
                        false_denials=(denied & auth).sum(),
                        unauthorized_grants=(~denied & ~auth).sum(),
                        malicious_denied=(denied & abuse).sum(),
                        unnecessary_challenges=((levels == 3) & auth).sum(),
                        challenges_failed=((levels == 3) & denied).sum(),
                        infer_ms=infer_ms,
                        mean_us=us.mean(),
                        p95_us=np.percentile(us, 95),
                        **{f"tier{i}": (levels == i).sum() for i in range(1, 5)},
                    )
                )
        print(seed, flush=True)
    pd.DataFrame(rows).to_csv(DEST / "l1.csv", index=False)


if __name__ == "__main__":
    main()
