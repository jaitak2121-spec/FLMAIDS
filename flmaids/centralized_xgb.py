"""Centralized baseline: XGBoost trained on the pooled user-day data (upper bound, no privacy)."""
import json
import time

import numpy as np

from . import config as C
from .access_control import causal_risk_probs
from .data import prepare
from .metrics import best_balanced_threshold, best_threshold, evaluate


def run(data=None, save=True):
    import xgboost as xgb

    d = data or prepare()
    ytr = d["train"]["y"]
    spw = float(np.sqrt((ytr == 0).sum() / max((ytr == 1).sum(), 1)))
    model = xgb.XGBClassifier(**C.XGB_PARAMS, base_score=0.5, scale_pos_weight=spw,
                              random_state=C.SEED, early_stopping_rounds=80)
    t0 = time.time()
    model.fit(d["train"]["X"], ytr, eval_set=[(d["val"]["X"], d["val"]["y"])], verbose=False)
    train_time = time.time() - t0

    p_val_raw = model.predict_proba(d["val"]["X"])[:, 1]
    p_test_raw = model.predict_proba(d["test"]["X"])[:, 1]
    raw_thr = best_threshold(d["val"]["y"], p_val_raw)
    s_val = causal_risk_probs(d["val"]["df"], p_val_raw, thr=raw_thr)
    s_test = causal_risk_probs(d["test"]["df"], p_test_raw, thr=raw_thr)
    thr = best_threshold(d["val"]["y"], s_val)
    bal_thr = best_balanced_threshold(d["val"]["y"], s_val)
    m = evaluate(d["test"]["y"], s_test, thr, d["test"]["df"], bal_thr=bal_thr)
    m.update(model="XGBoost (centralized)", raw_threshold=raw_thr, train_time_s=round(train_time, 1),
             best_iteration=int(getattr(model, "best_iteration", C.XGB_PARAMS["n_estimators"])))

    imp = sorted(zip(d["feat_cols"], model.feature_importances_), key=lambda t: -t[1])[:15]
    m["top_features"] = {k: round(float(v), 4) for k, v in imp}
    if save:
        C.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        np.save(C.RESULTS_DIR / "xgb_test_scores.npy", s_test)
        (C.RESULTS_DIR / "xgb_metrics.json").write_text(json.dumps(m, indent=2, default=str))
    return m, s_test


if __name__ == "__main__":
    print(json.dumps(run()[0], indent=2, default=str))
