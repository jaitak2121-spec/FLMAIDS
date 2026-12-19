"""Two local trees per visit. Validation-only sensitivity at fixed total trees."""

from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import pandas as pd
import xgboost as xgb
from sklearn.metrics import average_precision_score

from src.validation.bench import FRAME, PUB, SEEDS, aggregate_bagging, prepare, tree


def main():
    df = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    rows = []
    for seed in SEEDS[:5]:
        shards, (x, y), _, _ = prepare(df, "department", seed, 5)
        mats = [xgb.DMatrix(a, label=b, nthread=1) for a, b in shards]
        params = {
            "objective": "binary:logistic",
            "base_score": 0.5,
            "max_depth": 5,
            "scale_pos_weight": 5,
            "eta": 0.08,
            "reg_lambda": 1,
            "seed": seed,
            "nthread": 1,
            "tree_method": "hist",
        }
        raw = b""

        def fit(matrix, raw, params):
            booster = xgb.train(
                params, matrix, num_boost_round=2, xgb_model=tree(raw) if raw else None
            )
            end = booster.num_boosted_rounds()
            return [
                bytes(booster[i : i + 1].save_raw(raw_format="json"))
                for i in (end - 2, end - 1)
            ]

        with ThreadPoolExecutor(5) as pool:
            for step in range(1, 13):
                start = perf_counter()
                updates = list(
                    pool.map(fit, mats, [raw] * len(mats), [params] * len(mats))
                )
                for payload in (p for pair in updates for p in pair):
                    raw = aggregate_bagging(raw, payload)
                elapsed = perf_counter() - start
                model = tree(raw)
                assert model.num_boosted_rounds() == step * 10
                rows.append(
                    {
                        "seed": seed,
                        "round": step,
                        "trees": step * 10,
                        "update_s": elapsed,
                        "val_ap": average_precision_score(y, model.inplace_predict(x)),
                    }
                )
    pd.DataFrame(rows).to_csv(PUB / "local_steps.csv", index=False)


if __name__ == "__main__":
    main()
