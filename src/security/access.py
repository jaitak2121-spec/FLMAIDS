"""Serial lab policy. EWMA and tier mapping adapted from anuragbraveboy-sudo, PR 1.
Decision inputs and the trusted mock verifier belong to the service, never the requester.
"""

import math
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from src.validation.eligibility import flags


def calibrate(p, t):
    if not (0 <= p <= 1 and 0 < t <= 1):
        raise ValueError("invalid score or cutoff")
    return 0.7 * (p / t) if p <= t else 0.7 + 0.3 * ((p - t) / (1 - t))


def update(p, cut, previous, alpha):
    if not 0 < alpha <= 1:
        raise ValueError("invalid smoothing")
    v = calibrate(p, cut)
    mean = v if previous is None else alpha * v + (1 - alpha) * previous
    return max(v, mean), mean


def tier(risk):
    if not 0 <= risk <= 1:
        raise ValueError("invalid risk")
    return 4 if risk >= 0.7 else 3 if risk >= 0.45 else 2 if risk >= 0.2 else 1


def decision(risk, state):
    # Only real entitlement evidence can support resource authorization.
    if not state[0] or any(v is None for v in state):
        return 4
    return max(tier(risk), 3 if flags(*state) else 1)


class Gate:
    """In-memory, single-threaded simulator. One session per agent, monotonic request IDs."""

    def __init__(self, ttl=7, bits=128, fixed=False):
        self.bits = bits
        self.fixed = fixed
        if not ttl > 0:
            raise ValueError("invalid lifetime")
        self.ttl = ttl
        self.sessions = {}
        self.revoked = set()
        self.last = {}
        self.alerts = []
        self.grants = {}
        self.monitored = 0

    def revoke(self, user):
        self.sessions.pop(user, None)
        self.grants.pop(user, None)
        self.revoked.add(user)

    def reinstate(self, user):
        self.revoked.discard(user)

    def mock_approval(self, user, resource, seq, now):
        if user in self.revoked:
            raise PermissionError
        self.grants[user] = (resource, seq, now, now + 1)

    def request(self, user, resource, seq, now, level, data):
        if not math.isfinite(now) or level not in (1, 2, 3, 4):
            raise ValueError
        last_seq, last_time = self.last.get(user, (-1, -math.inf))
        if seq <= last_seq or now < last_time:
            raise PermissionError("replay")
        self.last[user] = (seq, now)
        grant = self.grants.pop(user, None)
        if user in self.revoked:
            return None
        if level == 4:
            self.revoke(user)
            self.alerts.append((user, resource, seq))
            return None
        if level == 3:
            self.sessions.pop(user, None)
            if (
                not grant
                or grant[:2] != (resource, seq)
                or not grant[2] <= now < grant[3]
            ):
                return None
        if user not in self.sessions or self.sessions[user][0] <= now:
            self.sessions[user] = (
                now + self.ttl,
                AESGCM(AESGCM.generate_key(bit_length=self.bits)),
                os.urandom(32),
            )
        _, cipher, master = self.sessions[user]
        nonce = seq.to_bytes(12, "big")
        aad = repr((user, resource, seq, level)).encode()
        if level >= 2:
            if level == 2:
                self.monitored += 1
            if self.fixed:
                msg = cipher.encrypt(nonce, data, aad)
                return cipher.decrypt(nonce, msg, aad)
            key = HKDF(
                algorithm=hashes.SHA256(), length=32, salt=os.urandom(16), info=aad
            ).derive(master)
            cipher = AESGCM(key)
        msg = cipher.encrypt(nonce, data, aad)
        return cipher.decrypt(nonce, msg, aad)


def replay(frame, states, scores, raw_cut, alpha, cut):
    """Day-close gate on the newly delivered booster outputs. No label inputs."""
    gate = Gate()
    previous = {}
    actions = []
    body = bytes(4096)
    for i, (user, day, account, value) in enumerate(
        zip(frame.user, frame.date, states, scores, strict=True)
    ):
        now = day.toordinal()
        if user in gate.revoked:
            gate.reinstate(user)  # simulated daily review
        risk, previous[user] = update(float(value), raw_cut, previous.get(user), alpha)
        level = decision(calibrate(risk, cut), account)
        if level == 3:
            gate.mock_approval(user, "demo", i, now)
        clear = gate.request(user, "demo", i, now, level, body)
        if clear != (None if level == 4 else body):
            raise RuntimeError("unexpected decision")
        actions.append(level)
    return actions
