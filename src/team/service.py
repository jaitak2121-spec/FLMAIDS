"""One 4 KiB simulated sensitive request per active account-day."""

import hmac
import json
import os
import random
from time import perf_counter_ns as now

import numpy as np
import pandas as pd

from flmaids.aee import AdaptiveEncryptionEngine
from src.security.access import Gate, calibrate, decision, tier, update
from src.security.policy import trace
from src.team.models import C, D, R, load, metrics, threshold
from src.team.transport import choose
from src.validation.eligibility import flags, proxy


class Service(Gate):
    def __init__(self, bits=256, fixed=False, ttl=7):
        super().__init__(ttl, bits, fixed)
        self.secret = os.urandom(32)
        self.proofs = {}
        self.signed = []

    def revoke(self, user):
        super().revoke(user)
        self.proofs.pop(user, None)

    def authorize(
        self, user, resource, seq, day, level, body, approve=False, cool=0, score=0.0
    ):
        if resource != "record" or not user or level not in (1, 2, 3, 4):
            raise PermissionError
        if user in self.revoked:
            raise PermissionError
        if seq <= self.last.get(user, (-1, 0))[0]:
            raise PermissionError
        prompt = False
        if level == 3:
            until, ceiling = self.proofs.get(user, (0, 0))
            if (
                day >= until
                or score > ceiling
                or user not in self.sessions
                or self.sessions[user][0] <= day
            ):
                if not approve:
                    raise PermissionError
                prompt = True
                self.proofs[user] = (day + cool, score)
            self.mock_approval(user, resource, seq, day)
        clear = self.request(user, resource, seq, day, level, body)
        if level == 4:
            msg = json.dumps([user, resource, seq, day, level]).encode()
            self.signed.append((msg, hmac.digest(self.secret, msg, "sha256")))
        return clear, prompt

    def verify(self, msg, signature):
        return hmac.compare_digest(hmac.digest(self.secret, msg, "sha256"), signature)


def tune(f, tr, v, selected):
    s = f.scenario.to_numpy()[v]
    y = s > 0
    ids = f.user[v].tolist()
    rows = []
    for seed in C["seeds"]:
        p = np.load(R / str(seed) / (selected + ".npz"))["p"][: v.sum()]
        raw = threshold(y, p)
        for alpha in C["alphas"]:
            a = trace(ids, p, raw, alpha)
            for factor in [0.9, 1.0, 1.1]:
                cut = min(0.999, threshold(y, a) * factor)
                pred = a >= cut
                fp = int((pred & ~y).sum())
                fn = int((~pred & y).sum())
                challenges = int(((a >= cut * 0.45 / 0.7) & ~pred & ~y).sum())
                rows.append(
                    {
                        "seed": seed,
                        "alpha": alpha,
                        "factor": factor,
                        "cut": cut,
                        "raw": raw,
                        "fp": fp,
                        "fn": fn,
                        "benign_challenges": challenges,
                        "cost": 5 * fn + fp + 0.1 * challenges,
                    }
                )
    z = pd.DataFrame(rows)
    a, b = z.groupby(["alpha", "factor"]).cost.mean().idxmin()
    z["selected"] = (z.alpha == a) & (z.factor == b)
    z.to_csv(D / "gate_validation.csv", index=False)
    return z[z.selected]


def serve(name, values, users, days, states, row, y, s, *, decisions=None):
    engine = AdaptiveEncryptionEngine()
    auth = Service(
        128 if name == "AES128" else 256, name in ("E5", "static", "resumed_gate")
    )
    previous = {}
    body = bytes(4096)
    times = []
    levels = []
    prompts = []
    risks = []
    enforcement = []
    for i, (p, u, day, state) in enumerate(
        zip(values, users, days, states, strict=True)
    ):
        start = now()
        if name == "original":
            if u in engine.revoked_users:
                engine.reinstate_user(u)
            aad = i.to_bytes(8, "big")
            packet, m = engine.process_access_request(
                u, p, row.raw, body, aad, alpha=0.25
            )
            level = m["tier"]
            score = m["risk"] / 100
            clear = engine.decrypt_payload(packet, u, aad)[0] if packet else None
            prompted = False
            elapsed = None
        else:
            alpha = 1.0 if name == "instant" else row.alpha
            if name == "prior":
                alpha = 0.5
            r, previous[u] = update(float(p), row.raw, previous.get(u), alpha)
            score = calibrate(r, row.prior if name == "prior" else row.cut)
            level = tier(score)
            if name == "static":
                level = 1
            elif name in ("prior", "cooldown", "Blend"):
                level = decision(score, state)
            elif not state[0] or any(a is None for a in state):
                level = 4
            elif name != "risk_only" and flags(*state) and level == 1:
                level = 2
            t = now()
            if u in auth.revoked:
                auth.reinstate(u)
            clear, prompted = auth.authorize(
                u,
                "record",
                i,
                day,
                level,
                body,
                True,
                0 if name in ["prior", "no_cache", "Blend"] else 3,
                score,
            )
            elapsed = now() - t
        times.append((now() - start) / 1000)
        assert clear == (None if level == 4 else body)
        enforcement.append(elapsed)
        prompts.append(prompted)
        levels.append(level)
        risks.append(score)
    if decisions is not None:
        decisions.extend(zip(levels, prompts, strict=True))
    assert all(auth.verify(*a) for a in auth.signed)
    levels = np.array(levels)
    deny = levels == 4
    prompts = np.array(prompts)
    m = metrics(y, deny.astype(float), 0.5, s)
    # Compute ranking statistics on risk, not hard decisions.
    from sklearn.metrics import average_precision_score, roc_auc_score

    for k in ["ap", "pr_auc", "roc_auc"]:
        del m[k]
    return dict(
        challenge_us=np.mean(np.asarray(enforcement)[prompts]) / 1000
        if prompts.any()
        else None,
        exposed_after_step=int(((levels == 3) & (y == 1)).sum()),
        seed=row.seed,
        policy=name,
        mean_us=np.mean(times),
        median_us=np.median(times),
        p95_us=np.percentile(times, 95),
        enforcement_us=None if name == "original" else np.mean(enforcement) / 1000,
        tier1=int((levels == 1).sum()),
        tier2=int((levels == 2).sum()),
        tier3=int((levels == 3).sum()),
        tier4=int(deny.sum()),
        challenges=int(prompts.sum()),
        benign_challenges=int(prompts[y == 0].sum()),
        malicious_allowed=int((~deny & (y == 1)).sum()),
        alerts_verified=len(auth.signed),
        ap=average_precision_score(y, risks),
        roc_auc=roc_auc_score(y, risks),
        **m,
    )


def run():
    f, tr, v, t, _ = load()
    selected = choose()
    chosen = tune(f, tr, v, selected)
    s = f.scenario.to_numpy()[t]
    y = (s > 0).astype(int)
    states = proxy(f)[-len(y) :]
    users = f.user[t].tolist()
    days = f.date[t].map(lambda a: a.toordinal()).tolist()
    rows = []
    for r in chosen.itertuples():
        scores = np.load(R / str(r.seed) / (selected + ".npz"))["p"]
        prior = threshold(
            f.scenario[v].gt(0), trace(f.user[v], scores[: v.sum()], r.raw, 0.5)
        )
        from types import SimpleNamespace

        row = SimpleNamespace(**r._asdict(), prior=prior)
        lock = pd.read_csv(
            "docs/security/target_validation.csv",
            converters={"raw": float, "cut": float},
        )
        frozen = lock[lock.chosen & lock.seed.eq(r.seed)].iloc[0]
        bp = np.load(R / str(r.seed) / "Blend-delivered.npy")
        check = serve("Blend", bp[v.sum() :], users, days, states, frozen, y, s)
        prior_result = (
            pd.read_csv("docs/security/target_test.csv").query("seed==@r.seed").iloc[0]
        )
        assert all(check[k] == prior_result[k] for k in ["tn", "tp", "fn", "fp"])
        rows.append(check)
        order = [
            "static",
            "original",
            "prior",
            "instant",
            "risk_only",
            "E5",
            "E6",
            "resumed_gate",
            "AES128",
            "no_cache",
            "cooldown",
        ]
        random.Random(r.seed).shuffle(order)
        for name in order:
            arm = (
                name
                if name in ("E5", "E6")
                else ("E4" if name == "resumed_gate" else "E3")
            )
            p = np.load(R / str(r.seed) / (arm + "-delivered.npy"))
            np.testing.assert_array_equal(p, scores)
            rows.append(serve(name, p[v.sum() :], users, days, states, row, y, s))
            print(r.seed, name, flush=True)
            pd.DataFrame(rows).to_csv(D / "access.csv", index=False)


if __name__ == "__main__":
    run()
