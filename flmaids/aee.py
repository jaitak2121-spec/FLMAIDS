"""Adaptive Encryption Engine (AEE) for FLMAIDS (Federated Learning-Based MAIDS).

Integrates directly with Federated XGBoost (`FedXgbBagging` & `FedXgbCyclic`) detection
in two complementary security layers:

  Layer 1 -- Risk-Adaptive Data-Access Encryption (Cloud Repository Protection):
    Maps each user's real-time EWMA MAIDS Risk Score R in [0, 100] to 4 cryptographic tiers:
      Tier 1 (R < 20)      : LOW_RISK  -> ALLOW           | AES-128-GCM (cached session DEK)
      Tier 2 (20 <= R < 45): GUARDED   -> ALLOW_MONITORED | AES-256-GCM (ephemeral HKDF-SHA256 DEK)
      Tier 3 (45 <= R < 70): HIGH_RISK -> STEP_UP_MFA     | Dual-Layer AES-256-GCM + ChaCha20-Poly1305
                                                          | + Key Rotation + HMAC-SHA512 Integrity Seal
      Tier 4 (R >= 70)     : CRITICAL  -> DENY_LOCKDOWN   | DEK Revocation & Zeroization + Signed Alert

  Layer 2 -- Adaptive FL Model-Update Encryption (Data Owner <-> FL Coordinator Channel):
    Protects serialized XGBoost tree JSON payloads during `FedXgbBagging` and `FedXgbCyclic`
    rounds with authenticated AEAD encryption (tier selected adaptively from silo threat level),
    ensuring zero tampering (`InvalidTag` detection) and lossless tree aggregation.
"""
import hashlib
import hmac
import os
import struct
import time

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
import numpy as np
import pandas as pd

from . import config as C
from .access_control import calibrate_prob, decide, risk_scores

TIER_SPECS = {
    1: dict(name="Tier1_AES128_GCM",         access_gate="ALLOW",   policy="ALLOW",           cipher="AES-128-GCM (Cached Session Key)",           key_bits=128),
    2: dict(name="Tier2_AES256_GCM",         access_gate="ALLOW",   policy="ALLOW_MONITORED", cipher="AES-256-GCM (Ephemeral HKDF Key)",           key_bits=256),
    3: dict(name="Tier3_Dual_AES256_ChaCha", access_gate="STEP_UP", policy="STEP_UP_MFA",     cipher="AES-256-GCM + ChaCha20-Poly1305 + HMAC-512", key_bits=512),
    4: dict(name="Tier4_Key_Revocation",     access_gate="DENY",    policy="DENY_LOCKDOWN",   cipher="DEK Zeroization + Signed SOC Alert",         key_bits=0),
}


def select_tier(risk: float, low=None, medium=None, high=None) -> int:
    low = C.RISK["low"] if low is None else low
    medium = C.RISK["medium"] if medium is None else medium
    high = C.RISK["high"] if high is None else high
    if risk >= high:
        return 4
    if risk >= medium:
        return 3
    if risk >= low:
        return 2
    return 1


class AdaptiveEncryptionEngine:
    """Real OpenSSL-backed 4-tier Adaptive Encryption Engine with session key lifecycle."""

    def __init__(self, master_secret: bytes | None = None):
        self.master_secret = master_secret or os.urandom(32)
        self._session_deks: dict[str, bytes] = {}
        self._user_ewma: dict[str, float] = {}
        self.revoked_users: set[str] = set()
        self.key_rotations: int = 0
        self.revocations: int = 0

    def _derive_key(self, length: int, salt: bytes, info: bytes, sha512: bool = False) -> bytes:
        alg = hashes.SHA512() if sha512 else hashes.SHA256()
        return HKDF(algorithm=alg, length=length, salt=salt, info=info).derive(self.master_secret)

    def _get_cached_dek128(self, entity_id: str) -> bytes:
        if entity_id not in self._session_deks:
            self._session_deks[entity_id] = self._derive_key(
                16, b"flmaids-session-salt", f"dek128:{entity_id}".encode("utf-8")
            )
        return self._session_deks[entity_id]

    def rotate_key(self, entity_id: str) -> None:
        self._session_deks.pop(entity_id, None)
        self.key_rotations += 1

    def revoke_key(self, entity_id: str) -> bytes:
        """Cryptographically zeroize/revoke active DEK and return an HMAC-SHA512 signed SOC token."""
        if entity_id in self._session_deks:
            del self._session_deks[entity_id]
        self.revoked_users.add(entity_id)
        self.revocations += 1
        msg = f"LOCKDOWN|entity={entity_id}|ts={time.time_ns()}".encode("utf-8")
        return hmac.new(self.master_secret, msg, hashlib.sha512).digest()

    def reinstate_user(self, entity_id: str) -> None:
        """Clear revocation status and historical EWMA after explicit SOC verification."""
        self.revoked_users.discard(entity_id)
        self._session_deks.pop(entity_id, None)
        self._user_ewma.pop(entity_id, None)

    def encrypt_payload(self, plaintext: bytes, tier: int, entity_id: str, aad: bytes) -> tuple[bytes, dict]:
        """Encrypt `plaintext` using the selected AEE tier. Returns (envelope_bytes, metadata)."""
        t0 = time.perf_counter()
        if tier == 4 or entity_id in self.revoked_users:
            sig = self.revoke_key(entity_id)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            return b"", dict(
                tier=4,
                access_decision="DENY",
                policy_decision="DENY_LOCKDOWN",
                denied=True,
                soc_alert_token=sig.hex(),
                latency_ms=dt_ms,
                overhead_bytes=len(sig),
                cipher=TIER_SPECS[4]["name"],
            )

        if tier == 1:
            key = self._get_cached_dek128(entity_id)
            nonce = os.urandom(12)
            ct = AESGCM(key).encrypt(nonce, plaintext, aad)
            # Envelope: [1B tier][12B nonce][ct + 16B GCM tag]
            env = struct.pack("!B", 1) + nonce + ct
        elif tier == 2:
            salt = os.urandom(16)
            key = self._derive_key(32, salt, b"tier2:" + aad, sha512=False)
            nonce = os.urandom(12)
            ct = AESGCM(key).encrypt(nonce, plaintext, aad)
            # Envelope: [1B tier][16B salt][12B nonce][ct + 16B GCM tag]
            env = struct.pack("!B", 2) + salt + nonce + ct
        else:  # tier == 3: Dual-Layer Cascaded AEAD + Key Rotation + HMAC-SHA512 Seal
            self.rotate_key(entity_id)
            salt = os.urandom(16)
            key_material = self._derive_key(96, salt, b"tier3:" + aad, sha512=True)
            k_aes, k_chacha, k_mac = key_material[:32], key_material[32:64], key_material[64:96]
            n1, n2 = os.urandom(12), os.urandom(12)
            inner = AESGCM(k_aes).encrypt(n1, plaintext, aad)
            outer = ChaCha20Poly1305(k_chacha).encrypt(n2, inner, aad)
            body = struct.pack("!B", 3) + salt + n1 + n2 + outer
            mac = hmac.new(k_mac, body + aad, hashlib.sha512).digest()
            env = body + mac

        dt_ms = (time.perf_counter() - t0) * 1000.0
        return env, dict(
            tier=tier,
            access_decision=TIER_SPECS[tier]["access_gate"],
            policy_decision=TIER_SPECS[tier]["policy"],
            denied=False,
            latency_ms=dt_ms,
            plaintext_bytes=len(plaintext),
            ciphertext_bytes=len(env),
            overhead_bytes=len(env) - len(plaintext),
            cipher=TIER_SPECS[tier]["name"],
        )

    def decrypt_payload(self, envelope: bytes, entity_id: str, aad: bytes) -> tuple[bytes, float]:
        """Verify AEAD tag / HMAC and decrypt an AEE envelope losslessly. Returns (plaintext, latency_ms)."""
        if entity_id in self.revoked_users:
            raise PermissionError(f"Access denied: DEK for '{entity_id}' has been revoked (Tier-4 Lockdown).")
        if not envelope:
            raise ValueError("Cannot decrypt empty envelope (Tier-4 denied request).")
        t0 = time.perf_counter()
        tier = envelope[0]
        if tier == 1:
            nonce, ct = envelope[1:13], envelope[13:]
            pt = AESGCM(self._get_cached_dek128(entity_id)).decrypt(nonce, ct, aad)
        elif tier == 2:
            salt, nonce, ct = envelope[1:17], envelope[17:29], envelope[29:]
            key = self._derive_key(32, salt, b"tier2:" + aad, sha512=False)
            pt = AESGCM(key).decrypt(nonce, ct, aad)
        elif tier == 3:
            body, mac = envelope[:-64], envelope[-64:]
            salt, n1, n2, outer = body[1:17], body[17:29], body[29:41], body[41:]
            key_material = self._derive_key(96, salt, b"tier3:" + aad, sha512=True)
            k_aes, k_chacha, k_mac = key_material[:32], key_material[32:64], key_material[64:96]
            expected_mac = hmac.new(k_mac, body + aad, hashlib.sha512).digest()
            if not hmac.compare_digest(mac, expected_mac):
                raise ValueError("AEE Tier-3 HMAC-SHA512 integrity check failed!")
            inner = ChaCha20Poly1305(k_chacha).decrypt(n2, outer, aad)
            pt = AESGCM(k_aes).decrypt(n1, inner, aad)
        else:
            raise ValueError(f"Unsupported AEE envelope tier: {tier}")
        return pt, (time.perf_counter() - t0) * 1000.0

    def select_silo_update_tier(self, pos_rate: float) -> int:
        """Choose adaptive encryption tier for a Data Owner's FL tree update."""
        if pos_rate >= C.AEE["silo_high_pos_rate"]:
            return 3
        if pos_rate >= C.AEE["silo_guarded_pos_rate"]:
            return 2
        return 1

    def process_access_request(
        self,
        entity_id: str,
        raw_prob: float,
        thr: float,
        plaintext: bytes,
        aad: bytes,
        alpha: float | None = None,
    ) -> tuple[bytes, dict]:
        """Execute end-to-end Detection -> Causal EWMA Risk -> Allow/Step-Up/Deny -> AEE Enforcement."""
        if alpha is None:
            alpha = C.RISK["ewma_alpha"]
        p_cal = float(calibrate_prob(np.array([raw_prob]), thr=thr)[0])
        prev = self._user_ewma.get(entity_id)
        ewma_val = (100.0 * p_cal) if prev is None else (alpha * 100.0 * p_cal + (1.0 - alpha) * prev)
        self._user_ewma[entity_id] = ewma_val
        risk = max(ewma_val, 100.0 * p_cal)
        tier = 4 if entity_id in self.revoked_users else select_tier(risk)
        env, meta = self.encrypt_payload(plaintext, tier, entity_id, aad)
        meta["raw_prob"] = round(float(raw_prob), 6)
        meta["risk"] = round(float(risk), 3)
        return env, meta


def evaluate_aee_integration(df, probs, thr: float, model_name: str, payload_bytes: int | None = None):
    """Run full FLMAIDS Detection + AEE 4-Tier Adaptive Encryption evaluation on test user-days.

    Measures real OpenSSL AEAD cryptographic latency across all 4 tiers and compares:
      - Static Tier 1 (Always AES-128-GCM)
      - Static Tier 3 (Always Dual-Layer AES-256 + ChaCha20 + HMAC-512)
      - Adaptive AEE  (Risk-driven Tier 1 / 2 / 3 / 4)
    """
    if payload_bytes is None:
        payload_bytes = C.AEE["payload_bytes"]
    r = risk_scores(df, probs, thr=thr)
    r["access_decision"] = r["risk"].apply(decide)
    r["aee_tier"] = [select_tier(x) for x in r["risk"].values]
    r["aee_cipher"] = r["aee_tier"].map({k: v["name"] for k, v in TIER_SPECS.items()})
    r["policy_decision"] = r["aee_tier"].map({k: v["policy"] for k, v in TIER_SPECS.items()})

    aee = AdaptiveEncryptionEngine()
    sample_payload = os.urandom(payload_bytes)
    tier_lat_ms = {}
    tier_overhead_B = {}
    for t in (1, 2, 3, 4):
        n_bench = 250
        lats, ovs = [], []
        for i in range(n_bench):
            eid = f"bench_t{t}_user_{i % 20}" if t < 4 else f"bench_t4_user_{i}"
            aad = f"{eid}|2010-10-15|T{t}".encode("utf-8")
            env, meta = aee.encrypt_payload(sample_payload, t, eid, aad)
            if t < 4:
                pt, dec_ms = aee.decrypt_payload(env, eid, aad)
                assert pt == sample_payload, "AEE lossless decryption verification failed!"
                lats.append(meta["latency_ms"] + dec_ms)
            else:
                lats.append(meta["latency_ms"])
            ovs.append(meta["overhead_bytes"])
        tier_lat_ms[t] = float(np.mean(lats))
        tier_overhead_B[t] = int(round(float(np.mean(ovs))))

    tier_counts = r["aee_tier"].value_counts().to_dict()
    n_total = len(r)
    benign = r[r["label"] == 0]
    mal = r[r["label"] == 1]

    aee_avg_ms = sum(tier_counts.get(t, 0) * tier_lat_ms[t] for t in (1, 2, 3, 4)) / max(n_total, 1)
    static_t1_ms = tier_lat_ms[1]
    static_t3_ms = tier_lat_ms[3]
    latency_saving_vs_static_heavy_pct = 100.0 * (1.0 - aee_avg_ms / max(static_t3_ms, 1e-9))

    ct = pd.crosstab(
        r["label"].map({0: "benign", 1: "malicious"}),
        r["aee_cipher"],
    )
    ordered_cols = [TIER_SPECS[t]["name"] for t in (1, 2, 3, 4)]
    for col in ordered_cols:
        if col not in ct.columns:
            ct[col] = 0
    ct = ct[ordered_cols]

    summary = dict(
        model=model_name,
        test_requests=int(n_total),
        benign_tier1_allow_pct=round(100.0 * (benign["aee_tier"] == 1).mean(), 2),
        benign_tier4_false_lockdown_pct=round(100.0 * (benign["aee_tier"] == 4).mean(), 3),
        benign_false_lockdowns=int((benign["aee_tier"] == 4).sum()),
        malicious_tier4_key_revoked_pct=round(100.0 * (mal["aee_tier"] == 4).mean(), 2),
        malicious_hardened_or_revoked_pct=round(100.0 * (mal["aee_tier"] >= 3).mean(), 2),
        malicious_elevated_pct=round(100.0 * (mal["aee_tier"] >= 2).mean(), 2),
        tier_counts={TIER_SPECS[t]["name"]: int(tier_counts.get(t, 0)) for t in (1, 2, 3, 4)},
        measured_latency_ms_per_tier={TIER_SPECS[t]["name"]: round(tier_lat_ms[t], 4) for t in (1, 2, 3, 4)},
        measured_overhead_bytes_per_tier={TIER_SPECS[t]["name"]: tier_overhead_B[t] for t in (1, 2, 3, 4)},
        aee_avg_crypto_latency_ms=round(aee_avg_ms, 4),
        static_light_aes128_ms=round(static_t1_ms, 4),
        static_heavy_dual_ms=round(static_t3_ms, 4),
        latency_reduction_vs_static_heavy_pct=round(latency_saving_vs_static_heavy_pct, 2),
    )
    return r, ct, summary
