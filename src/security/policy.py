"""Validate smoothing on previous windows. Compare static and adaptive release."""

import json
from time import perf_counter_ns as tick

import numpy as np
import pandas as pd
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.security.access import Gate, calibrate, decision, tier, update
from src.security.experiment import PUB, reference
from src.validation.audit import metrics
from src.validation.bench import FRAME, SEEDS, prepare, threshold, tree
from src.validation.eligibility import inputs

ALPHAS = [0.1, 0.25, 0.5, 0.75, 1.0]


def trace(ids, p, cut, alpha):
    state = {}
    values = []
    for user, x in zip(ids, p):
        v, state[user] = update(float(x), cut, state.get(user), alpha)
        values.append(v)
    return np.array(values)


def select():
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    _, (x, y), _, _ = prepare(f, "department", 17, 5)
    valid = f[f.date.ge("2010-11-01")]
    rows = []
    for seed in SEEDS:
        ref = reference(seed, 5)
        p = tree(ref.with_suffix(".model").read_bytes()).inplace_predict(x)
        cutoff = threshold(y, p)
        assert cutoff == json.loads(ref.with_suffix(".json").read_text())["threshold"]
        for alpha in ALPHAS:
            v = trace(valid.user, p, cutoff, alpha)
            cut = threshold(y, v)
            rows.append(
                dict(
                    seed=seed,
                    alpha=alpha,
                    cut=cut,
                    raw_cut=cutoff,
                    **metrics(y, v, cut, valid.scenario.to_numpy()),
                )
            )
    frame = pd.DataFrame(rows)
    best = frame.groupby("alpha").f1.mean().idxmax()
    frame["selected"] = frame.alpha == best
    frame.to_csv(PUB / "alpha.csv", index=False)
    return frame[frame.selected]


def evaluate():
    chosen = select()
    # Private PR checkout is used only for the original reference measurement.
    from flmaids.access_control import causal_risk_probs
    from flmaids.aee import AdaptiveEncryptionEngine

    f, x, state = inputs()
    ids = pd.factorize(f.user)[0].tolist()
    dates = (f.date - f.date.min()).dt.days.to_numpy().tolist()
    y = f.scenario.to_numpy() > 0
    body = bytes(4096)
    rows = []
    for r in chosen.itertuples():
        ref = reference(r.seed, 5)
        p = np.load(ref.with_suffix(".npy"))
        expected = trace(ids, p, r.raw_cut, 0.25)
        pr = causal_risk_probs(
            pd.DataFrame({"user": ids, "day": dates, "label": y}), p, r.raw_cut
        )
        np.testing.assert_allclose(pr, expected, atol=1e-6)
        smooth = trace(ids, p, r.raw_cut, r.alpha)
        stages = ["AES128", "AES256", "original", "improved"]
        np.random.default_rng(r.seed).shuffle(stages)
        model = tree(ref.with_suffix(".model").read_bytes())
        for stage in stages:
            gate = Gate()
            old = AdaptiveEncryptionEngine()
            cipher = AESGCM(
                AESGCM.generate_key(bit_length=128 if stage == "AES128" else 256)
            )
            hist = {}
            latency = []
            crypto = []
            actions = []
            inference = []
            first = {}
            blocked = {}
            # Simulated approval for every challenge isolates policy from MFA success.
            for i, (u, day) in enumerate(zip(ids, dates)):
                if u in gate.revoked:
                    gate.reinstate(u)
                if u in old.revoked_users:
                    old.reinstate_user(u)
                t = tick()
                value = float(model.inplace_predict(x[i : i + 1])[0])
                a = tick()
                if stage == "improved":
                    v, hist[u] = update(value, r.raw_cut, hist.get(u), r.alpha)
                    level = decision(calibrate(v, r.cut), state[i])
                    if level == 3:
                        gate.mock_approval(u, "demo", i, day)
                    b = tick()
                    out = gate.request(u, "demo", i, day, level, body)
                elif stage == "original":
                    v, hist[u] = update(value, r.raw_cut, hist.get(u), 0.25)
                    level = tier(v)
                    aad = str((u, i)).encode()
                    b = tick()
                    msg, _ = old.encrypt_payload(body, level, u, aad)
                    out = None if level == 4 else old.decrypt_payload(msg, u, aad)[0]
                else:
                    level = 1
                    b = tick()
                    nonce = i.to_bytes(12, "big")
                    out = cipher.decrypt(
                        nonce, cipher.encrypt(nonce, body, b"demo"), b"demo"
                    )
                end = tick()
                assert value == p[i] and out == (None if level == 4 else body)
                latency.append((end - t) / 1000)
                inference.append((a - t) / 1000)
                crypto.append((end - b) / 1000)
                actions.append(level)
                if y[i]:
                    first.setdefault(u, day)
                    if level == 4:
                        blocked.setdefault(u, day)
            level = np.array(actions)
            deny = level == 4
            pred = deny if stage in ["improved", "original"] else p >= r.raw_cut
            if stage == "improved":
                np.testing.assert_array_equal(pred, smooth >= r.cut)
            if stage == "original":
                np.testing.assert_array_equal(pred, expected >= 0.7)
            delays = [v - first[k] for k, v in blocked.items()]
            rows.append(
                dict(
                    seed=r.seed,
                    policy=stage,
                    alpha=r.alpha
                    if stage == "improved"
                    else 0.25
                    if stage == "original"
                    else None,
                    alerts=(len(gate.alerts) if stage == "improved" else None),
                    monitor=(level == 2).sum(),
                    step_up=(level == 3).sum(),
                    unnecessary_step_up=((level == 3) & ~y).sum(),
                    identified=len({u for u, hit in zip(ids, pred & y) if hit}),
                    insiders=len(first),
                    denied_insiders=len(blocked),
                    false_denials=deny[~y].sum(),
                    false_deny_rate=deny[~y].mean(),
                    malicious_denials=deny[y].sum(),
                    deny_rate=deny[y].mean(),
                    first_bad_to_block_days=np.mean(delays) if delays else None,
                    alert_to_deny_days=0 if delays else None,
                    latency_us=np.mean(latency),
                    median_us=np.median(latency),
                    p95_us=np.percentile(latency, 95),
                    inference_us=np.mean(inference),
                    enforcement_us=np.mean(crypto),
                    **{
                        k: v
                        for k, v in metrics(
                            y, pred.astype(float), 0.5, f.scenario.to_numpy()
                        ).items()
                        if k not in ("ap", "pr_auc", "roc_auc")
                    },
                )
            )
            print(r.seed, stage, rows[-1]["latency_us"], flush=True)
            pd.DataFrame(rows).to_csv(PUB / "policy.csv", index=False)


if __name__ == "__main__":
    evaluate()
