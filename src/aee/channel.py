"""In-process authenticated payload experiment. No transport or persistent key store."""

import hmac
import os
from time import perf_counter_ns

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305


class Channel:
    """One ephemeral, one-direction channel with ordered, single-use messages."""

    def __init__(self, tier, scope):
        if tier not in (1, 2, 3):
            raise ValueError("Only tiers 1-3 can send")
        self.tier = tier
        self.prefix = os.urandom(4)
        self.scope = f"FLMAIDS/v1/{scope}/{tier}/".encode()
        self.keys = [AESGCM(AESGCM.generate_key(bit_length=128 if tier == 1 else 256))]
        if tier == 3:
            self.keys.append(ChaCha20Poly1305(ChaCha20Poly1305.generate_key()))
        self.mac_key = os.urandom(32) if tier == 3 and scope == "request" else None
        self.sent = self.received = 0
        self.ns = self.volume = 0

    def revoke(self):
        self.keys.clear()
        self.mac_key = None

    def seal(self, payload, context):
        if not self.keys:
            raise PermissionError("Channel revoked")
        start = perf_counter_ns()
        nonce = self.prefix + self.sent.to_bytes(8, "big")
        self.sent += 1
        aad = self.scope + nonce + context
        for cipher in self.keys:
            payload = cipher.encrypt(nonce, payload, aad)
        self.ns += perf_counter_ns() - start
        packet = nonce + payload
        if self.mac_key:
            packet += hmac.digest(self.mac_key, packet, "sha256")
        return packet

    def open(self, packet, context):
        if not self.keys:
            raise PermissionError("Channel revoked")
        start = perf_counter_ns()
        if self.mac_key:
            if not hmac.compare_digest(
                packet[-32:], hmac.digest(self.mac_key, packet[:-32], "sha256")
            ):
                raise InvalidTag
            packet = packet[:-32]
        nonce = packet[:12]
        if nonce != self.prefix + self.received.to_bytes(8, "big"):
            raise ValueError("Unexpected sequence")
        aad = self.scope + nonce + context
        payload = packet[12:]
        for cipher in reversed(self.keys):
            payload = cipher.decrypt(nonce, payload, aad)
        self.received += 1
        self.ns += perf_counter_ns() - start
        return payload

    def transfer(self, payload, context):
        packet = self.seal(payload, context)
        decoded = self.open(packet, context)
        self.volume += len(packet)
        if decoded != payload:
            raise RuntimeError("Payload mismatch")
        return decoded


def policy(score, cutoff):
    """T4 is a simulated request-level block at the locked detection cutoff."""
    if not (0 <= score <= 1 and 0 < cutoff <= 1):
        raise ValueError("Invalid risk or cutoff")
    if score >= cutoff:
        return 4
    if score >= cutoff / 2:
        return 3
    return 2 if score >= cutoff / 10 else 1


def request(score, cutoff, payload, context, active=None):
    tier = policy(score, cutoff)
    if tier == 4:
        # Invalidate an existing local grant, and deny the current request.
        if active is not None:
            active.revoke()
        return tier, None
    return tier, Channel(tier, "request").transfer(payload, context)
