"""Verification test suite for Zero-Risk-Check `Hybrid PQ-TLS 1.3 + 0-RTT PSK` (`hybrid_krish/`)."""
import json
from pathlib import Path
import sys

from cryptography.exceptions import InvalidSignature, InvalidTag
from pqcrypto import InvalidSignatureError

HYBRID_ROOT = Path(__file__).resolve().parents[1]
if str(HYBRID_ROOT) not in sys.path:
    sys.path.insert(0, str(HYBRID_ROOT))

from flmaids.hybrid_pqtls import (
    HybridPQIdentity,
    HybridPQTLS13PSKTransport,
    handshake_hybrid_pqtls,
)


def test_hybrid_1rtt_handshake_and_0rtt_psk_resumption():
    ch = HybridPQTLS13PSKTransport()
    payload = b"FLMAIDS_XGBOOST_TREE_UPDATE_PAYLOAD" * 64
    aad1 = b"pqtls13|cyclic|step=1|k=0"
    rec1, m1 = ch.encrypt_record(payload, "silo_0", aad1)
    assert ch.handshakes == 1 and ch.psk_resumptions == 0
    assert m1["handshake_bytes"] > 8000 and m1["record_overhead_bytes"] == 29
    pt1, _ = ch.decrypt_record(rec1, "silo_0", aad1)
    assert pt1 == payload

    # Second round must use 0-RTT PSK resumption with 0 handshake bytes
    aad2 = b"pqtls13|cyclic|step=8|k=0"
    rec2, m2 = ch.encrypt_record(payload, "silo_0", aad2)
    assert ch.handshakes == 1 and ch.psk_resumptions == 1
    assert m2["handshake_bytes"] == 0 and m2["record_overhead_bytes"] == 29
    pt2, _ = ch.decrypt_record(rec2, "silo_0", aad2)
    assert pt2 == payload


def test_tamper_and_aad_replay_rejection():
    ch = HybridPQTLS13PSKTransport()
    rec, _ = ch.encrypt_record(b"trusted-data-user-record", "user_1", b"req=1")

    # 1-bit ciphertext corruption must fail AES-256-GCM tag check
    bad = bytearray(rec)
    bad[len(bad) // 2] ^= 0x01
    tamper_rejected = False
    try:
        ch.decrypt_record(bytes(bad), "user_1", b"req=1")
    except InvalidTag:
        tamper_rejected = True
    assert tamper_rejected, "Tampered Hybrid PQ-TLS record was not rejected!"

    # Replay with different AAD context must fail
    replay_rejected = False
    try:
        ch.decrypt_record(rec, "user_1", b"req=2")
    except InvalidTag:
        replay_rejected = True
    assert replay_rejected, "Cross-request AAD replay was not rejected!"


def test_dual_signature_forgery_rejection():
    cli = HybridPQIdentity("client_a")
    attacker = HybridPQIdentity("attacker")
    msg = b"HYBRID-TRANSCRIPT"
    ec_sig, pq_sig = cli.sign_dual(msg)
    cli.verify_dual(msg, ec_sig, pq_sig)

    _, forged_pq = attacker.sign_dual(msg)
    pq_rejected = False
    try:
        cli.verify_dual(msg, ec_sig, forged_pq)
    except InvalidSignatureError:
        pq_rejected = True
    assert pq_rejected, "Forged ML-DSA-65 signature must be rejected!"

    forged_ec, _ = attacker.sign_dual(msg)
    ec_rejected = False
    try:
        cli.verify_dual(msg, forged_ec, pq_sig)
    except InvalidSignature:
        ec_rejected = True
    assert ec_rejected, "Forged ECDSA-P256 signature must be rejected!"


def test_saved_hybrid_results_integrity():
    rdir = HYBRID_ROOT / "results"
    required = [
        "hybrid_pqtls_summary.json",
        "table1_fl_50_50_balanced_accuracy.csv",
        "table2_transport_protocols_comparison.csv",
        "table3_handshake_byte_breakdown.csv",
        "hybrid_pqtls_transport_comparison.png",
        "hybrid_pqtls_fl_detection_curves.png",
    ]
    for f in required:
        p = rdir / f
        assert p.exists() and p.stat().st_size > 0, f"Missing artifact: {p}"

    s = json.loads((rdir / "hybrid_pqtls_summary.json").read_text())
    cyc = s["fl_detection"]["cyclic"]
    bag = s["fl_detection"]["bagging"]
    assert abs(cyc["balanced_accuracy"] - 0.9735) < 1e-3
    assert abs(bag["balanced_accuracy"] - 0.9641) < 1e-3
    assert cyc["insiders_detected"] == "14/14" and bag["insiders_detected"] == "13/14"
    assert cyc["utility_loss_pct"] == 0.0 and bag["utility_loss_pct"] == 0.0
    assert s["psk_latency_saved_vs_uncached_hybrid_pqtls_pct"] > 99.0


if __name__ == "__main__":
    test_hybrid_1rtt_handshake_and_0rtt_psk_resumption()
    test_tamper_and_aad_replay_rejection()
    test_dual_signature_forgery_rejection()
    test_saved_hybrid_results_integrity()
    print("[OK] All 4 Hybrid PQ-TLS 1.3 + 0-RTT PSK verification tests passed.")
