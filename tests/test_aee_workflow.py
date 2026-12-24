import pytest
from cryptography.exceptions import InvalidTag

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

    with pytest.raises(PermissionError):
        aee.decrypt_payload(env, "user_42", aad)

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
    corrupted[-1] ^= 0xFF  # Corrupt trailing HMAC-SHA512 byte
    with pytest.raises((ValueError, InvalidTag)):
        aee.decrypt_payload(bytes(corrupted), entity_id="silo_3", aad=b"r=1|silo=3")
