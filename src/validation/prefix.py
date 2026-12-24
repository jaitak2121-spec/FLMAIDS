"""Supply the missing 5-tree pooled validation point by slicing saved models."""

import pandas as pd
from sklearn.metrics import average_precision_score

from src.validation.bench import FRAME, PUB, SEEDS, WORK, XGB, prepare, tree


def main():
    f = pd.read_parquet(FRAME, filters=[("date", "<", pd.Timestamp("2011-01-01"))])
    _, (x, y), _, _ = prepare(f, "iid", 17, 1)
    df = pd.read_csv(PUB / "budgets.csv")
    for arm in ("primary", "alternative"):
        for seed in SEEDS[:5]:
            model = tree((WORK / f"{arm}/{seed}-pooled-1/XGBoost.model").read_bytes())
            mask = (df.arm == arm) & (df.seed == seed) & (df.method == XGB)
            df.loc[mask, "ap_at_1m_exposures"] = average_precision_score(
                y, model.inplace_predict(x, iteration_range=(0, 5))
            )
    df.to_csv(PUB / "budgets.csv", index=False)


if __name__ == "__main__":
    main()
