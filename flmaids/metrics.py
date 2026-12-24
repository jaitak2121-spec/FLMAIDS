"""Evaluation metrics shared by the centralized and federated models."""
import numpy as np
from sklearn.metrics import (average_precision_score, balanced_accuracy_score,
                             confusion_matrix, f1_score, precision_recall_curve,
                             roc_auc_score, roc_curve)


def best_threshold(y, p):
    """Threshold maximising F1 on the validation set."""
    if y.sum() == 0:
        return 0.5
    pr, rc, th = precision_recall_curve(y, p)
    f1 = 2 * pr * rc / np.clip(pr + rc, 1e-12, None)
    return float(th[np.nanargmax(f1[:-1])]) if len(th) else 0.5


def best_balanced_threshold(y, p, specificity_target=0.97):
    """Validation-calibrated threshold at target validation specificity (default 97% TNR / 3% FPR)."""
    neg = p[y == 0]
    if len(neg) == 0:
        return 0.5
    return float(np.quantile(neg, specificity_target))


def evaluate(y, p, thr, df=None, bal_thr=None):
    yhat = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, yhat, labels=[0, 1]).ravel()
    roc_bal_acc = float("nan")
    if 0 < y.sum() < len(y):
        fpr_c, tpr_c, _ = roc_curve(y, p)
        roc_bal_acc = float(np.max(0.5 * (tpr_c + (1.0 - fpr_c))))
    yhat_bal = (p >= (bal_thr if bal_thr is not None else thr)).astype(int)
    val_bal_acc = float(balanced_accuracy_score(y, yhat_bal)) if 0 < y.sum() < len(y) else float("nan")
    m = dict(
        threshold=thr,
        balanced_threshold=float(bal_thr if bal_thr is not None else thr),
        balanced_accuracy=val_bal_acc,
        roc_balanced_accuracy=roc_bal_acc,
        roc_auc=roc_auc_score(y, p) if 0 < y.sum() < len(y) else float("nan"),
        pr_auc=average_precision_score(y, p) if y.sum() else float("nan"),
        precision=tp / max(tp + fp, 1), recall=tp / max(tp + fn, 1),
        f1=f1_score(y, yhat, zero_division=0), fpr=fp / max(fp + tn, 1),
        accuracy=(tp + tn) / len(y), tp=int(tp), fp=int(fp), fn=int(fn), tn=int(tn),
    )
    if df is not None:  # insider-level detection: an insider is caught if any malicious day is flagged
        bad = df.assign(hit=yhat)[df["label"].values == 1]
        if len(bad):
            m["insiders_detected"] = f"{int(bad.groupby('user')['hit'].max().sum())}/{bad['user'].nunique()}"
            if "scenario" in df:
                m["recall_by_scenario"] = {int(s): round(float(g["hit"].mean()), 3)
                                           for s, g in bad.groupby("scenario")}
    return m
