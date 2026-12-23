"""Run against an isolated, reviewed PR export on PYTHONPATH, never import at runtime."""

from unittest.mock import patch

import numpy as np
import pandas as pd
import xgboost as xgb
from flmaids import federated_xgb as pr
from flmaids import flower_app as app

from src.validation.bench import BAG, WORK, prepare, tree
from src.validation.bridge import FEATURES, FRAME, context_features, split, study


def main():
    f = pd.read_parquet(FRAME)
    train, v, test = split(f)
    a = np.log1p(f[FEATURES].to_numpy(float))
    x = np.column_stack(
        [(a - a[train].mean(0)) / a[train].std(0), context_features(f)]
    ).astype("f")
    f["org_unit"] = f.user.map(study.directory(None)).fillna("unknown")
    f["label"] = f.scenario.gt(0).astype(int)
    f["day"] = f.date
    d = {}
    for k, m in zip(["train", "val", "test"], [train, v, test]):
        idx = f[m].sort_values(["user", "day"]).index
        d[k] = {
            "X": x[idx],
            "y": f.label.to_numpy()[idx],
            "df": f.loc[
                idx, ["user", "day", "org_unit", "scenario", "label"]
            ].reset_index(drop=True),
        }
    rows = []
    for fn in (pr.run_bagging, pr.run_cyclic):
        old = None
        for use in (False, True):
            r, s, _, _ = fn(data=d, use_aee=use, save=False, verbose=False)
            if use:
                np.testing.assert_array_equal(s, old)
            else:
                old = s
            rows.append(
                {
                    k: r[k]
                    for k in [
                        "model",
                        "best_round",
                        "accuracy",
                        "balanced_accuracy",
                        "precision",
                        "recall",
                        "f1",
                        "pr_auc",
                        "fp",
                        "tp",
                        "insiders_detected",
                        "train_time_s",
                        "comm_MB_total",
                        "aee_fl_crypto_ms",
                    ]
                }
            )
    pd.DataFrame(rows).to_csv("docs/security/review.csv", index=False)
    with patch.object(app, "prepare", return_value=d):
        for name in ["fedxgb_bagging", "fedxgb_cyclic"]:
            app.run_flower(strategy_name=name, rounds=2)
    # Same shards, parameters and final tree count, contributor aggregation vs baseline.
    shards, (vx, _), _, _ = prepare(f[f.date.lt("2011-01-01")], "department", 17, 5)
    mats = [xgb.DMatrix(x, label=y, nthread=1) for x, y in shards]
    raw = None
    for _ in range(24):
        updates = []
        for mat in mats:
            params = {
                "objective": "binary:logistic",
                "base_score": 0.5,
                "eta": 0.08,
                "seed": 17,
                "nthread": 1,
                "reg_lambda": 1,
                "tree_method": "hist",
                "max_depth": 5,
                "scale_pos_weight": 5,
            }
            b = xgb.train(
                params,
                mat,
                1,
                xgb_model=pr._load_booster(xgb, raw, params) if raw else None,
            )
            end = b.num_boosted_rounds()
            updates.append(bytes(b[end - 1 : end].save_raw("json")))
        for update in updates:
            raw = pr.flower_bagging_aggregate(raw, update)
    ref = tree((WORK / "primary/17-department-5" / (BAG + ".model")).read_bytes())
    np.testing.assert_array_equal(
        tree(raw).inplace_predict(vx), ref.inplace_predict(vx)
    )
    print("Matched validation scores")


if __name__ == "__main__":
    main()
