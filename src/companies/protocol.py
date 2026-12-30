"""Frozen company-study definitions shared by the demo and benchmark."""

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

SOURCES = ["file", "http", "device", "logon", "email"]
FEATURES = (
    SOURCES
    + [x + "_offhours" for x in SOURCES]
    + ["Logon", "Logoff", "Connect", "Disconnect", "mail_bytes", "attachments"]
)
VALID = "2025-09-01"
TEST = "2025-11-01"


def split(dates):
    return np.where(
        dates < VALID, "train", np.where(dates < TEST, "validation", "test")
    )


def onset(f):
    return f.label.eq(1) & f.groupby("user").label.shift(fill_value=0).eq(0)


def metrics(y, p, c):
    a = p >= c
    tn, fp, fn, tp = np.bincount(2 * y + a, minlength=4)
    r = tp / max(1, tp + fn)
    f = fp / max(1, fp + tn)
    return {
        "accuracy": (tn + tp) / len(y),
        "balanced": (1 + r - f) / 2,
        "precision": tp / max(tp + fp, 1),
        "recall": r,
        "f1": 2 * tp / max(1, 2 * tp + fp + fn),
        "fpr": f,
        "ap": average_precision_score(y, p),
        "roc": roc_auc_score(y, p),
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
    }


def choose(y, p, beta):
    prec, r, t = precision_recall_curve(y, p)
    b = beta**2
    return float(
        t[np.argmax(((1 + b) * prec * r / np.maximum(b * prec + r, 1e-10))[:-1])]
    )


def rule(y, p, limit):
    f, r, c = roc_curve(y, p, drop_intermediate=False)
    ok = (f <= limit) & np.isfinite(c)
    return float(c[np.argmax(np.where(ok, r - f, -np.inf))])


def spec(method, i):
    if method != "FedXgbBagging":
        raise ValueError(method)
    return [("equal", 3, 2, 0.4, 1), ("equal", 5, 10, 0.4, 1)][i]
