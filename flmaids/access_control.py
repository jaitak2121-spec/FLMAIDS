"""Risk Score Generation + Access Control & Policy Engine (the FLMAIDS cloud-side pipeline).

Calibrates model probability relative to the validation F1-optimal threshold `thr` so that
`p == thr` maps to the `DENY` cutoff (`70.0`), applies causal EWMA user-history smoothing,
and issues unified Access Control (`ALLOW` / `STEP_UP` / `DENY`) and 4-Tier AEE policy decisions:

  - Risk < 20.0         -> Access: ALLOW   | Sub-policy: ALLOW           (Tier 1: AES-128-GCM cached DEK)
  - 20.0 <= Risk < 45.0 -> Access: ALLOW   | Sub-policy: ALLOW_MONITORED (Tier 2: AES-256-GCM ephemeral HKDF)
  - 45.0 <= Risk < 70.0 -> Access: STEP_UP | Sub-policy: STEP_UP_MFA     (Tier 3: Dual AEAD + HMAC-512 + Rotation)
  - Risk >= 70.0        -> Access: DENY    | Sub-policy: DENY_LOCKDOWN   (Tier 4: DEK Zeroization + SOC Alert)
"""
import numpy as np
import pandas as pd

from . import config as C


def calibrate_prob(probs, thr=0.5, high_cut=None):
    if high_cut is None:
        high_cut = C.RISK["high"] / 100.0
    probs = np.asarray(probs, dtype=float)
    thr = float(np.clip(thr, 1e-4, 0.9999))
    scaled = np.where(
        probs <= thr,
        (probs / thr) * high_cut,
        high_cut + ((probs - thr) / (1.0 - thr)) * (1.0 - high_cut),
    )
    return np.clip(scaled, 0.0, 1.0)


def risk_scores(df, probs, thr=0.5, alpha=None):
    """Compute strictly causal per-user EWMA risk scores R in [0, 100]."""
    if alpha is None:
        alpha = C.RISK["ewma_alpha"]
    r = df[["user", "day", "label"]].copy()
    r["p"] = np.asarray(probs, dtype=float)
    r["p_cal"] = calibrate_prob(r["p"].values, thr=thr)
    r = r.sort_values(["user", "day"])
    ewma = 100.0 * r.groupby("user")["p_cal"].transform(lambda s: s.ewm(alpha=alpha, adjust=False).mean())
    r["risk"] = np.maximum(ewma, 100.0 * r["p_cal"])  # never smooth away an acute exfiltration spike
    return r


def causal_risk_probs(df, probs, thr=0.5, alpha=None):
    """Return causal per-user EWMA risk scores normalized to [0, 1] in `df`'s exact row order."""
    return (risk_scores(df, probs, thr=thr, alpha=alpha).sort_index()["risk"].values / 100.0).astype(np.float32)


def decide(risk, medium=None, high=None):
    """High-level 3-state Access Control Gate (`ALLOW`, `STEP_UP`, `DENY`)."""
    if medium is None:
        medium = C.RISK["medium"]
    if high is None:
        high = C.RISK["high"]
    if risk >= high:
        return "DENY"       # block data access, revoke session DEK, alert SOC
    if risk >= medium:
        return "STEP_UP"    # step-up MFA + hardened dual-layer encryption
    return "ALLOW"          # permit access (Tier 1 standard or Tier 2 monitored)


def access_control_report(df, probs, thr=0.5, alpha=None):
    r = risk_scores(df, probs, thr=thr, alpha=alpha)
    r["access_decision"] = r["risk"].apply(decide)
    summary = pd.crosstab(r["label"].map({0: "benign", 1: "malicious"}), r["access_decision"])
    for col in ("ALLOW", "STEP_UP", "DENY"):
        if col not in summary.columns:
            summary[col] = 0
    return r, summary[["ALLOW", "STEP_UP", "DENY"]]
