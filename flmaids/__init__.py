"""FLMAIDS: Federated Learning-Based Malicious Agent Identification and Data Security Framework."""

from . import config
from .access_control import access_control_report, calibrate_prob, causal_risk_probs, decide, risk_scores
from .aee import AdaptiveEncryptionEngine, TIER_SPECS, evaluate_aee_integration, select_tier

__version__ = "1.0.0"
__all__ = [
    "AdaptiveEncryptionEngine",
    "TIER_SPECS",
    "access_control_report",
    "calibrate_prob",
    "causal_risk_probs",
    "config",
    "decide",
    "evaluate_aee_integration",
    "risk_scores",
    "select_tier",
]
