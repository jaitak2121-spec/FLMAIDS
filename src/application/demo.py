"""Real loopback FL. Each worker owns one department and receives models over mutual TLS."""

import os
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from flmaids.aee import AdaptiveEncryptionEngine, select_tier
from src.application.core import GRID, OUT, SEEDS, clients, metrics, threshold, train
from src.application.recovery import reviewed_policy
from src.application.study import locked
from src.security.identity import generate
from src.security.policy import trace
from src.security.tls import Context
from src.workloads.transport import connect

# profile, tickets, socket lifetime (exchanges), adaptive employee encryption
MODES = {
    "classical": ("S2", True, 1, False),
    "lattice": ("S4", False, 1, False),
    "fresh": ("H1", False, 1, False),
    "psk": ("H1", True, 1, False),
    "adaptive": ("H1", True, 1, True),
    "persistent": ("H1", False, 0, False),
    "recovery": ("H1", True, 12, False),
}


class Link:
    def __init__(self, root, site, node, mode, pool):
        suite, self.resume, self.lifetime, _ = MODES[mode]
        self.ctx = (
            Context(root, suite, "server", resume=self.resume),
            Context(root, suite, f"client{site}", resume=self.resume),
        )
        self.node = node
        self.pool = pool
        self.site = site
        self.run = os.urandom(16)
        self.seq = 1
        self.s = None
        self.full = []
        self.reused = []
        self.wire = self.payload = self.write = self.read = 0
        self.log = sha256()
        self.delivered = []

    def client(self, args):
        raw = self.c.receive()
        if args is None:
            self.delivered.append(raw)
            reply = sha256(raw).digest()
        else:
            reply = self.node.learn(raw, *args)
        self.c.send(reply)
        return sha256(raw).digest(), sha256(reply).digest()

    def transfer(self, raw, args):
        if self.s is None:
            self.s, self.c = connect(
                self.pool,
                *self.ctx,
                self.run,
                self.site,
                self.seq,
                self.resume and self.seq > 1,
            )
            (self.reused if self.s.reused else self.full).append(
                1000 * max(self.s.handshake, self.c.handshake)
            )
        job = self.pool.submit(self.client, args)
        self.s.send(raw)
        reply = self.s.receive()
        received, sent = job.result()
        if (
            received != sha256(raw).digest()
            or sent != sha256(reply).digest()
            or (args is None and reply != received)
        ):
            raise ValueError("Delivery mismatch")
        self.log.update(received + sent)
        self.payload += len(raw) + len(reply)
        if self.lifetime and self.seq % self.lifetime == 0:
            self.close()
        self.seq += 1
        return reply

    def close(self):
        if self.s is not None:
            self.c.close()
            self.s.close()
            self.wire += self.s.count
            self.write += self.s.write_ns + self.c.write_ns
            self.read += self.s.read_ns + self.c.read_ns
            self.s = None

    def predict(self, window):
        pairs = [self.node.predict(raw, window) for raw in self.delivered]
        return pairs[0][0], np.mean([p for _, p in pairs], axis=0)


class Links:
    def __init__(self, root, nodes, mode, pool):
        self.sites = [Link(root, i + 1, n, mode, pool) for i, n in enumerate(nodes)]

    def exchange(self, i, raw, args):
        return self.sites[i].transfer(raw, args)

    def distribute(self, model):
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(lambda link: link.transfer(model, None), self.sites))

    def predict(self, window):
        return tuple(
            np.concatenate(xs)
            for xs in zip(*(s.predict(window) for s in self.sites), strict=True)
        )

    def stats(self):
        full = [ms for s in self.sites for ms in s.full]
        resumed = [ms for s in self.sites for ms in s.reused]
        return {
            "full": len(full),
            "resumed": len(resumed),
            "full_ms": np.mean(full),
            "resumed_ms": np.mean(resumed) if resumed else None,
            "write_cpu_ms": sum(s.write for s in self.sites) / 1e6,
            "read_cpu_ms": sum(s.read for s in self.sites) / 1e6,
            "wire_bytes": sum(s.wire for s in self.sites),
            "payload_bytes": sum(s.payload for s in self.sites),
            "transcript": sha256(
                b"".join(s.log.digest() for s in self.sites)
            ).hexdigest(),
        }


def policy(nodes, p, cut, adaptive, display):
    events = pd.concat([n.events for n in nodes], ignore_index=True)
    risk = trace(events.user, p, cut, 0.25)
    aee = AdaptiveEncryptionEngine()
    fixed = AESGCM(AESGCM.generate_key(bit_length=256))
    payload = bytes(4096)
    levels = []
    outcomes = []
    start = perf_counter()
    for seq, (e, v) in enumerate(zip(events.itertuples(), risk, strict=True)):
        level = select_tier(100 * v, 20, 45, 70)
        levels.append(level)
        # Account holds survive subsequent days. MFA has no automatic approval.
        if e.user in aee.revoked_users:
            outcomes.append(4)
            continue
        aad = f"{e.user}|{e.timestamp}|{seq}|{level}".encode()
        if level == 4:
            aee.revoke_key(e.user)
        elif level == 3:
            aee.rotate_key(e.user)
        elif adaptive:
            env, _ = aee.encrypt_payload(payload, level, e.user, aad)
            if aee.decrypt_payload(env, e.user, aad)[0] != payload:
                raise ValueError("AEE data mismatch")
        else:
            nonce = seq.to_bytes(12, "big")
            if fixed.decrypt(nonce, fixed.encrypt(nonce, payload, aad), aad) != payload:
                raise ValueError("Resource data mismatch")
        outcomes.append(level)
    elapsed = perf_counter() - start
    if display:
        carried = sum(a == 4 and b != 4 for a, b in zip(outcomes, levels, strict=True))
        print(
            f"Revoked accounts pending review {len(aee.revoked_users)} | direct tier 4 {levels.count(4)} | lower-tier days still blocked {carried}"
        )
        for level in [1, 2, 3, 4]:
            ix = np.flatnonzero(np.array(outcomes) == level)
            if len(ix):
                j = ix[0]
                print(
                    events.timestamp[j],
                    events.user[j],
                    f"score={p[j]:.4f} risk={100 * risk[j]:.2f}",
                    ["", "ALLOW", "MONITOR", "STEP-UP / HOLD", "DENY / REVOKE"][level],
                )
        print(
            "Employee decisions",
            dict(
                zip(
                    ["allow", "monitor", "step-up", "deny"],
                    np.bincount(outcomes, minlength=5)[1:].tolist(),
                )
            ),
        )
    return dict(
        access_us=1e6 * elapsed / len(events),
        policy_s=elapsed,
        **{f"tier{i}": levels.count(i) for i in range(1, 5)},
        **{f"decision{i}": outcomes.count(i) for i in range(1, 5)},
        decisions_digest=sha256(bytes(outcomes)).hexdigest(),
    )


def execute(root, mode, seed, display=False, review=None):
    lock = locked()
    method = lock["security_method"]
    ids = lock[method]
    start = perf_counter()
    nodes = clients(lock.get("prefix", {}).get(method, "") + GRID[ids[0]][0], True)
    if display:
        print(
            "FLMAIDS |", method, "|", mode, "| X25519MLKEM768 / ML-DSA-65 / AES-256-GCM"
        )
        for n in nodes:
            print(n.name, "ready | local training days", n.data.num_row())
    models = []
    with ThreadPoolExecutor(12) as pool:
        links = Links(root, nodes, mode, pool)
        stage = perf_counter()
        try:
            for idx in ids:
                raw, _ = train(nodes, method, idx, seed, links, display)
                links.distribute(raw)
                models.append(raw)
        finally:
            for site in links.sites:
                site.close()
        fl_s = perf_counter() - stage
        data = links.stats()
        cut = threshold(*links.predict("validation"))
        y, p = links.predict("test")
    stats = metrics(y, p, cut)
    ref = (
        pd.read_csv(OUT / "detection.csv")
        .query("seed==@seed and method==@method")
        .iloc[0]
    )
    if (
        sha256(b"".join(models)).hexdigest() != ref.model_digest
        or sha256(p.tobytes()).hexdigest() != ref.prediction_digest
        or not np.isclose(cut, ref.cut)
    ):
        raise ValueError("Checkpoint or score mismatch")
    if review is None:
        policy_data = policy(nodes, p, cut, MODES[mode][3], display)
    else:
        if review not in ("missing", "simulated"):
            raise ValueError("Unknown review mode")
        policy_data = reviewed_policy(
            nodes, p, cut, MODES[mode][3], display, approve=review == "simulated"
        )
    total = perf_counter() - start
    if review is not None:
        # Counterfactual on the exact same delivered scores, outside the timer.
        baseline = reviewed_policy(nodes, p, cut, MODES[mode][3], False, approve=False)
        if (
            baseline["decisions_digest"]
            != policy(nodes, p, cut, False, False)["decisions_digest"]
        ):
            raise ValueError("Unreviewed decisions changed")
        policy_data.update({"baseline_" + k: v for k, v in baseline.items()})
        policy_data["review"] = review
    if display:
        print(
            f"ALERTS {stats['tp'] + stats['fp']} | detected {stats['tp']} of {sum(y)} malicious days | correct benign {stats['tn']} | F1 {stats['f1']:.3f}"
        )
        print(
            f"Verified global model and predictions | {data['full']} full / {data['resumed']} resumed | {data['wire_bytes'] / 1e6:.2f} MB | {total:.2f} s"
        )
    return dict(
        mode=mode,
        seed=seed,
        method=method,
        fl_s=fl_s,
        total_s=total,
        **data,
        overhead_bytes=data["wire_bytes"] - data["payload_bytes"],
        verified=True,
        **policy_data,
    )


def main(benchmark=False, review=None):
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        generate(root, 5, ["S2", "S4", "H1"] if benchmark else ["H1"])
        if not benchmark:
            return execute(root, "recovery", SEEDS[0], True, review)
        for seed in SEEDS[:3]:
            modes = list(MODES)
            random.Random(seed).shuffle(modes)
            for mode in modes:
                row = execute(root, mode, seed, review=review)
                print(seed, mode, row["total_s"], flush=True)
                rows.append(row)
    results = pd.DataFrame(rows)
    assert (
        results.groupby("seed")[["transcript", "payload_bytes", "decisions_digest"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    if review is not None:
        results.to_csv(OUT / "reviewed_security.csv", index=False, mode="x")
    else:
        results.to_csv(OUT / "security.csv", index=False)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--review", choices=["missing", "simulated"])
    args = parser.parse_args()
    main(args.benchmark, args.review)
