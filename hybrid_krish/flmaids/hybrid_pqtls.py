"""Zero-Risk-Check Post-Quantum Transport Security Protocols for FLMAIDS.

Threat Model:
  - Purchased Cloud Server (`FL Coordinator` + `MAIDS Detection` + `Data Repository`) is TRUSTED.
  - Participating Data Owners (7 organizational silos) and authenticated Data Users are TRUSTED endpoints.
  - External network links (`Data Owner <-> Cloud` and `Cloud <-> Data User`) are UNTRUSTED (exposed to
    eavesdropping, Harvest-Now-Decrypt-Later quantum adversaries, and active spoofing/tampering).
  - Because endpoints are trusted, NO per-request risk-score switching is required in the transport layer.

Implements 4 Risk-Free Transport Protocols using real OpenSSL 3.5 + NIST FIPS 203/204 primitives:
  1. `Classical TLS 1.3 mTLS + PSK`   : `X25519 + ECDSA-P256 + 0-RTT PSK + AES-256-GCM`
  2. `Static Lattice PQC (No PSK)`    : `ML-KEM-768 + ML-DSA-65 + AES-256-GCM` (fresh handshake per transfer)
  3. `Hybrid PQ-TLS 1.3 (No PSK)`     : `X25519 + ML-KEM-768 + ECDSA-P256 + ML-DSA-65 + AES-256-GCM` (no PSK)
  4. `Hybrid PQ-TLS 1.3 + 0-RTT PSK`  : `1-RTT` `X25519 + ML-KEM-768` + `ECDSA-P256 + ML-DSA-65` initial mutual
                                        handshake -> `0-RTT PSK` resumed `AES-256-GCM` (Proposed Best)
"""
import hashlib
import os
import struct
import time

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from pqcrypto.kem import ml_kem_768
from pqcrypto.sign import ml_dsa_65


class ClassicalIdentity:
    """Classical X.509 mTLS identity (`ECDSA-P256`)."""

    def __init__(self, entity_id: str):
        self.entity_id = entity_id
        self.ec_sk = ec.generate_private_key(ec.SECP256R1())
        self.ec_pk = self.ec_sk.public_key()

    def sign(self, msg: bytes) -> bytes:
        return self.ec_sk.sign(msg, ec.ECDSA(hashes.SHA256()))

    def verify(self, msg: bytes, sig: bytes) -> None:
        self.ec_pk.verify(sig, msg, ec.ECDSA(hashes.SHA256()))


class PurePQIdentity:
    """Pure Post-Quantum mTLS identity (`ML-DSA-65`, NIST FIPS 204)."""

    def __init__(self, entity_id: str):
        self.entity_id = entity_id
        self.pq_pk, self.pq_sk = ml_dsa_65.keygen()

    def sign(self, msg: bytes) -> bytes:
        return ml_dsa_65.sign(self.pq_sk, msg)

    def verify(self, msg: bytes, sig: bytes) -> None:
        ml_dsa_65.verify(self.pq_pk, msg, sig)


class HybridPQIdentity:
    """Hybrid Classical + Post-Quantum mTLS identity (`ECDSA-P256 + ML-DSA-65`)."""

    def __init__(self, entity_id: str):
        self.entity_id = entity_id
        self.ec_sk = ec.generate_private_key(ec.SECP256R1())
        self.ec_pk = self.ec_sk.public_key()
        self.pq_pk, self.pq_sk = ml_dsa_65.keygen()

    def sign_dual(self, msg: bytes) -> tuple[bytes, bytes]:
        return self.ec_sk.sign(msg, ec.ECDSA(hashes.SHA256())), ml_dsa_65.sign(self.pq_sk, msg)

    def verify_dual(self, msg: bytes, ec_sig: bytes, pq_sig: bytes) -> None:
        self.ec_pk.verify(ec_sig, msg, ec.ECDSA(hashes.SHA256()))
        ml_dsa_65.verify(self.pq_pk, msg, pq_sig)


def handshake_classical_mtls(cli: ClassicalIdentity, srv: ClassicalIdentity) -> dict:
    """1-RTT Classical TLS 1.3 mutual handshake (`X25519 + ECDSA-P256`)."""
    t0 = time.perf_counter()
    sx_sk = x25519.X25519PrivateKey.generate()
    sx_pk = sx_sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    cx_sk = x25519.X25519PrivateKey.generate()
    cx_pk = cx_sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

    ss_c = cx_sk.exchange(x25519.X25519PublicKey.from_public_bytes(sx_pk))
    ss_s = sx_sk.exchange(x25519.X25519PublicKey.from_public_bytes(cx_pk))
    assert ss_c == ss_s

    th = hashlib.sha256(cli.entity_id.encode() + b"|" + srv.entity_id.encode() + cx_pk + sx_pk).digest()
    s_sig = srv.sign(b"SRV|" + th)
    srv.verify(b"SRV|" + th, s_sig)
    c_sig = cli.sign(b"CLI|" + th)
    cli.verify(b"CLI|" + th, c_sig)

    kb = HKDF(hashes.SHA256(), 64, th[:16], b"TLS13-Classical-KeySchedule").derive(ss_c)
    master, psk = kb[:32], kb[32:64]
    tnonce = os.urandom(12)
    ticket = AESGCM(master).encrypt(tnonce, psk, b"PSK")
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return dict(
        master_secret=master,
        psk_secret=psk,
        handshake_ms=dt_ms,
        handshake_bytes=len(cx_pk) + len(sx_pk) + len(s_sig) + len(c_sig) + len(tnonce) + len(ticket),
    )


def handshake_static_pqc(cli: PurePQIdentity, srv: PurePQIdentity) -> dict:
    """1-RTT Pure Static PQC mutual handshake (`ML-KEM-768 + ML-DSA-65`, no classical hybrid backup)."""
    t0 = time.perf_counter()
    kem_pk, kem_sk = ml_kem_768.keygen()
    kem_ct, ss_c = ml_kem_768.encaps(kem_pk)
    ss_s = ml_kem_768.decaps(kem_sk, kem_ct)
    assert ss_c == ss_s

    th = hashlib.sha384(cli.entity_id.encode() + b"|" + srv.entity_id.encode() + kem_pk + kem_ct).digest()
    s_sig = srv.sign(b"SRV|" + th)
    srv.verify(b"SRV|" + th, s_sig)
    c_sig = cli.sign(b"CLI|" + th)
    cli.verify(b"CLI|" + th, c_sig)

    session_key = HKDF(hashes.SHA384(), 32, th[:16], b"Static-PQC-KeySchedule").derive(ss_c)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    return dict(
        session_key=session_key,
        handshake_ms=dt_ms,
        handshake_bytes=len(kem_pk) + len(kem_ct) + len(s_sig) + len(c_sig),
    )


def handshake_hybrid_pqtls(cli: HybridPQIdentity, srv: HybridPQIdentity, issue_psk: bool = True) -> dict:
    """1-RTT Hybrid PQ-TLS 1.3 mutual handshake (`X25519 + ML-KEM-768` + `ECDSA-P256 + ML-DSA-65`)."""
    t0 = time.perf_counter()
    sx_sk = x25519.X25519PrivateKey.generate()
    sx_pk = sx_sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    kem_pk, kem_sk = ml_kem_768.keygen()

    cx_sk = x25519.X25519PrivateKey.generate()
    cx_pk = cx_sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

    kem_ct, ss_pq_c = ml_kem_768.encaps(kem_pk)
    ss_ecc_c = cx_sk.exchange(x25519.X25519PublicKey.from_public_bytes(sx_pk))

    ss_pq_s = ml_kem_768.decaps(kem_sk, kem_ct)
    ss_ecc_s = sx_sk.exchange(x25519.X25519PublicKey.from_public_bytes(cx_pk))
    assert ss_pq_c == ss_pq_s and ss_ecc_c == ss_ecc_s

    th = hashlib.sha384(
        cli.entity_id.encode() + b"|" + srv.entity_id.encode() + cx_pk + sx_pk + kem_pk + kem_ct
    ).digest()

    s_ec, s_pq = srv.sign_dual(b"SRV-HYBRID|" + th)
    srv.verify_dual(b"SRV-HYBRID|" + th, s_ec, s_pq)

    c_ec, c_pq = cli.sign_dual(b"CLI-HYBRID|" + th)
    cli.verify_dual(b"CLI-HYBRID|" + th, c_ec, c_pq)

    kb = HKDF(
        algorithm=hashes.SHA384(),
        length=64,
        salt=th[:16],
        info=b"FLMAIDS-Hybrid-PQTLS13-KeySchedule",
    ).derive(ss_ecc_c + ss_pq_c)
    master_secret, psk_secret = kb[:32], kb[32:64]

    ticket_bytes = 0
    if issue_psk:
        tnonce = os.urandom(12)
        ticket = AESGCM(master_secret).encrypt(tnonce, psk_secret, b"PSK-TICKET")
        ticket_bytes = len(tnonce) + len(ticket)

    dt_ms = (time.perf_counter() - t0) * 1000.0
    keyshare_bytes = len(cx_pk) + len(sx_pk) + len(kem_pk) + len(kem_ct)
    sig_bytes = len(s_ec) + len(s_pq) + len(c_ec) + len(c_pq)

    return dict(
        master_secret=master_secret,
        psk_secret=psk_secret,
        handshake_ms=dt_ms,
        handshake_bytes=keyshare_bytes + sig_bytes + ticket_bytes,
        x25519_bytes=len(cx_pk) + len(sx_pk),
        mlkem768_pk_bytes=len(kem_pk),
        mlkem768_ct_bytes=len(kem_ct),
        ecdsa_mutual_sig_bytes=len(s_ec) + len(c_ec),
        mldsa65_mutual_sig_bytes=len(s_pq) + len(c_pq),
        psk_ticket_bytes=ticket_bytes,
    )


class HybridPQTLS13PSKTransport:
    """Zero-Risk-Check `Hybrid PQ-TLS 1.3 + 0-RTT PSK` Transport Channel (`AES-256-GCM`).

    - First connection for each trusted `entity_id` executes full 1-RTT Hybrid PQ-mTLS handshake
      (`X25519 + ML-KEM-768` + `ECDSA-P256 + ML-DSA-65`) and caches the `0-RTT PSK` secret.
    - Subsequent FL rounds and Data User transfers resume via `0-RTT PSK` + per-record `HKDF-SHA384`
      derived `AES-256-GCM` without any risk-score branching or cipher downgrading.
    """

    def __init__(self):
        self.cloud_id = HybridPQIdentity("flmaids_trusted_cloud")
        self.client_ids: dict[str, HybridPQIdentity] = {}
        self.sessions: dict[str, dict] = {}
        self.handshakes = 0
        self.psk_resumptions = 0
        self.total_handshake_ms = 0.0
        self.total_handshake_bytes = 0

    def ensure_session(self, entity_id: str) -> tuple[dict, float, int]:
        if entity_id in self.sessions:
            return self.sessions[entity_id], 0.0, 0
        cid = HybridPQIdentity(entity_id)
        self.client_ids[entity_id] = cid
        hs = handshake_hybrid_pqtls(cid, self.cloud_id, issue_psk=True)
        self.sessions[entity_id] = hs
        self.handshakes += 1
        self.total_handshake_ms += hs["handshake_ms"]
        self.total_handshake_bytes += hs["handshake_bytes"]
        return hs, hs["handshake_ms"], hs["handshake_bytes"]

    def encrypt_record(self, plaintext: bytes, entity_id: str, aad: bytes) -> tuple[bytes, dict]:
        sess, hs_ms, hs_bytes = self.ensure_session(entity_id)
        t0 = time.perf_counter()
        if hs_bytes == 0:
            self.psk_resumptions += 1
        nonce = os.urandom(12)
        traffic_key = HKDF(
            algorithm=hashes.SHA384(),
            length=32,
            salt=nonce,
            info=b"HybridPQTLS13-0RTT-AES256GCM|" + aad,
        ).derive(sess["psk_secret"])
        ct = AESGCM(traffic_key).encrypt(nonce, plaintext, aad)
        # TLS 1.3 Application Data Record: [1B 0x17][12B nonce][ciphertext + 16B GCM tag]
        record = struct.pack("!B", 0x17) + nonce + ct
        rec_ms = (time.perf_counter() - t0) * 1000.0
        rec_ov = len(record) - len(plaintext)
        return record, dict(
            handshake_ms=hs_ms,
            record_enc_ms=rec_ms,
            total_enc_ms=hs_ms + rec_ms,
            handshake_bytes=hs_bytes,
            record_overhead_bytes=rec_ov,
            total_overhead_bytes=hs_bytes + rec_ov,
        )

    def decrypt_record(self, record: bytes, entity_id: str, aad: bytes) -> tuple[bytes, float]:
        if entity_id not in self.sessions:
            raise KeyError(f"No established Hybrid PQ-TLS session for '{entity_id}'")
        if not record or record[0] != 0x17:
            raise ValueError("Invalid Hybrid PQ-TLS 1.3 record header")
        sess = self.sessions[entity_id]
        t0 = time.perf_counter()
        nonce, ct = record[1:13], record[13:]
        traffic_key = HKDF(
            algorithm=hashes.SHA384(),
            length=32,
            salt=nonce,
            info=b"HybridPQTLS13-0RTT-AES256GCM|" + aad,
        ).derive(sess["psk_secret"])
        pt = AESGCM(traffic_key).decrypt(nonce, ct, aad)
        return pt, (time.perf_counter() - t0) * 1000.0
