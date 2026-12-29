"""Local, serial employee session gate. The TLS reconnect policy is separate."""

import json
import secrets
from dataclasses import dataclass
from hashlib import sha256
from time import perf_counter

import numpy as np
import pandas as pd
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from flmaids.aee import AdaptiveEncryptionEngine
from src.security.policy import trace

DAY = 86400
RESOURCE = "demo-4k"


@dataclass(frozen=True)
class Review:
    user: str
    resource: str
    incident: int
    issued: int
    nonce: str

    def message(self, role):
        return json.dumps(
            [
                "FLMAIDS-review-v1",
                role,
                self.user,
                self.resource,
                self.incident,
                self.issued,
                self.nonce,
            ]
        ).encode()


class SessionGate:
    """Service-owned clock and risk. Only trusted reviewers hold signing keys."""

    def __init__(self, identity, admin, adaptive=False, *, sustained=False):
        if identity.public_bytes_raw() == admin.public_bytes_raw():
            raise ValueError("Independent authorities required")
        self.identity = identity
        self.admin = admin
        self.adaptive = adaptive
        self.blocked = {}
        self.sessions = {}
        self.last = {}
        self.restored = 0
        self.sustained = sustained
        self.low_since = {}

    def _verified(self, request, reply, now):
        if (
            not isinstance(reply, tuple)
            or len(reply) != 2
            or not all(isinstance(v, bytes) for v in reply)
        ):
            return False
        if not request.issued <= now < request.issued + 300:
            return False
        try:
            self.identity.verify(reply[0], request.message("identity-and-mfa"))
            self.admin.verify(reply[1], request.message("review-and-entitlement"))
        except InvalidSignature:
            return False
        return True

    def request(self, user, now, level, review=None):
        if not isinstance(now, int) or level not in (1, 2, 3, 4) or not user:
            raise ValueError("Invalid service event")
        if now <= self.last.get(user, -1):
            raise PermissionError("Repeated or stale account event")
        self.last[user] = now
        if level != 1:
            self.low_since.pop(user, None)
        if level == 4:
            self.sessions.pop(user, None)
            self.blocked[user] = now
            return 4
        if user in self.blocked:
            incident = self.blocked[user]
            if level != 1 or now - incident < DAY or review is None:
                return 4
            if self.sustained and now - self.low_since.setdefault(user, now) < DAY:
                return 4
            req = Review(user, RESOURCE, incident, now, secrets.token_hex(16))
            # Synchronous trusted service only. Each reply is usable for one request.
            try:
                evidence, finished = review(req)
            except (TimeoutError, ConnectionError, TypeError, ValueError):
                return 4
            if not isinstance(finished, int) or not self._verified(
                req, evidence, finished
            ):
                return 4
            if self.last.get(user) != now or self.blocked.get(user) != incident:
                return 4
            self.last[user] = finished
            self.low_since.pop(user, None)
            del self.blocked[user]
            self.restored += 1
        if level == 3:
            self.sessions.pop(user, None)
            return 3
        if user not in self.sessions or self.sessions[user][0] <= now:
            cipher = (
                AdaptiveEncryptionEngine()
                if self.adaptive
                else AESGCM(AESGCM.generate_key(bit_length=256))
            )
            self.sessions[user] = (now + 7 * DAY, cipher)
        _, cipher = self.sessions[user]
        aad = json.dumps([user, RESOURCE, now, level]).encode()
        data = bytes(4096)
        if self.adaptive:
            env, _ = cipher.encrypt_payload(data, level, user, aad)
            clear, _ = cipher.decrypt_payload(env, user, aad)
        else:
            nonce = now.to_bytes(12, "big")
            clear = cipher.decrypt(nonce, cipher.encrypt(nonce, data, aad), aad)
        if clear != data:
            raise ValueError("Resource delivery mismatch")
        return level


def reviewed_policy(
    nodes, p, cut, adaptive, display, *, approve, sustained=False, observe=None
):
    """Explicit scenario fixture. The gate never receives event labels."""
    events = pd.concat([n.events for n in nodes], ignore_index=True)
    times = (
        pd.to_datetime(events.timestamp, utc=True).dt.as_unit("s").astype("int64")
    ).tolist()
    risk = trace(events.user, p, cut, 0.25)
    levels = np.searchsorted([0.2, 0.45, 0.7], risk, side="right") + 1
    identity, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    gate = SessionGate(
        identity.public_key(), admin.public_key(), adaptive, sustained=sustained
    )

    def simulated_review(req):
        # Optimistic bound: a fresh successful MFA and positive human review
        # for every eligible case. No claim that an actual reviewer would agree.
        return (
            identity.sign(req.message("identity-and-mfa")),
            admin.sign(req.message("review-and-entitlement")),
        ), req.issued

    start = perf_counter()
    outcomes = np.array(
        [
            gate.request(u, ts, int(k), simulated_review if approve else None)
            for u, ts, k in zip(events.user, times, levels, strict=True)
        ]
    )
    elapsed = perf_counter() - start
    # Evaluation only, after all authorization decisions are complete.
    y = np.concatenate([n.windows["test"][1] for n in nodes]).astype(bool)
    if observe is not None:
        observe(events.timestamp, risk, levels, outcomes)
    carried = (outcomes == 4) & (levels < 4)
    if display:
        print(
            "Simulated employee review:",
            "all eligible approvals" if approve else "no approvals",
        )
        print(
            f"Restorations {gate.restored} | pending {len(gate.blocked)} | direct deny {sum(levels == 4)} | carried {sum(carried)}"
        )
        print(
            "Employee decisions",
            dict(
                zip(
                    ["allow", "monitor", "step-up", "deny"],
                    np.bincount(outcomes, minlength=5)[1:].tolist(),
                    strict=True,
                )
            ),
        )
    return dict(
        restored=gate.restored,
        pending=len(gate.blocked),
        policy_s=elapsed,
        access_us=elapsed * 1e6 / len(y),
        decisions_digest=sha256(bytes(outcomes.tolist())).hexdigest(),
        **{f"tier{k}": int((levels == k).sum()) for k in range(1, 5)},
        **{f"decision{k}": int((outcomes == k).sum()) for k in range(1, 5)},
        **{
            f"{cls}_{key}": int((mask & condition).sum())
            for cls, mask in [("benign", ~y), ("malicious", y)]
            for key, condition in [
                ("direct", levels == 4),
                ("carried", carried),
                ("held", outcomes == 3),
                ("released", outcomes <= 2),
            ]
        },
    )
