from pathlib import Path
import sys

from cryptography.exceptions import InvalidTag

# Ensure `krish/` takes precedence when running from either repo root or `krish/`
KRISH_ROOT = Path(__file__).resolve().parents[1]
if str(KRISH_ROOT) not in sys.path:
    sys.path.insert(0, str(KRISH_ROOT))

from flmaids.aee import AdaptiveEncryptionEngine, TIER_SPECS
from flmaids.verify_workflow import (
    verify_cryptographic_tamper_resistance,
    verify_detection_to_allow_deny_workflow,
    verify_saved_results_and_metrics,
)


def test_end_to_end_allow_step_up_deny_workflow():
    verify_detection_to_allow_deny_workflow()


def test_aee_tamper_and_replay_rejection():
    verify_cryptographic_tamper_resistance()


def test_published_aee_metrics_and_tables():
    verify_saved_results_and_metrics("org")


def test_revocation_blocks_decryption_until_soc_reinstatement():
    aee = AdaptiveEncryptionEngine()
    payload = b"sensitive-cloud-record"
    aad = b"user_42|2010-11-01|rec_9"

    env, meta = aee.process_access_request("user_42", raw_prob=0.05, thr=0.50, plaintext=payload, aad=aad)
    assert meta["access_decision"] == "ALLOW" and meta["tier"] == 1
    pt, _ = aee.decrypt_payload(env, "user_42", aad)
    assert pt == payload

    # Trigger Tier-4 critical lockdown
    env_deny, meta_deny = aee.process_access_request("user_42", raw_prob=0.95, thr=0.50, plaintext=payload, aad=aad)
    assert env_deny == b"" and meta_deny["denied"] is True and meta_deny["access_decision"] == "DENY"
    assert meta_deny["tier"] == 4 and TIER_SPECS[4]["policy"] == "DENY_LOCKDOWN"

    blocked = False
    try:
        aee.decrypt_payload(env, "user_42", aad)
    except PermissionError:
        blocked = True
    assert blocked, "Expected PermissionError for revoked user_42"

    # Reinstate after SOC clearance
    aee.reinstate_user("user_42")
    env_ok, meta_ok = aee.process_access_request("user_42", raw_prob=0.05, thr=0.50, plaintext=payload, aad=aad)
    assert not meta_ok["denied"] and meta_ok["access_decision"] == "ALLOW"
    pt_ok, _ = aee.decrypt_payload(env_ok, "user_42", aad)
    assert pt_ok == payload


def test_tier3_hmac_integrity_failure():
    aee = AdaptiveEncryptionEngine()
    env, meta = aee.encrypt_payload(b"tree_update_json", tier=3, entity_id="silo_3", aad=b"r=1|silo=3")
    assert meta["access_decision"] == "STEP_UP"
    corrupted = bytearray(env)
    corrupted[-1] ^= 0xFF
    failed = False
    try:
        aee.decrypt_payload(bytes(corrupted), entity_id="silo_3", aad=b"r=1|silo=3")
    except (ValueError, InvalidTag):
        failed = True
    assert failed, "Expected HMAC integrity failure on corrupted Tier-3 envelope"


if __name__ == "__main__":
    test_end_to_end_allow_step_up_deny_workflow()
    test_aee_tamper_and_replay_rejection()
    test_published_aee_metrics_and_tables()
    test_revocation_blocks_decryption_until_soc_reinstatement()
    test_tier3_hmac_integrity_failure()
    print("\n[OK] All 5 test_aee_workflow tests passed.")
