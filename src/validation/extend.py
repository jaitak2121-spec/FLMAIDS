"""Fixed sensitivity runs after initial reporting. Never select from test scores."""

import pandas as pd
import torch

from src.validation.bench import (
    AVG,
    BAG,
    CYC,
    DEFAULT,
    MLP,
    PROX,
    PUB,
    SEEDS,
    WORK,
    XGB,
    evaluate,
    run,
)


def main():
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    for seed in SEEDS[5:]:
        run("repeat", seed, "pooled", 1, [XGB])
        for mode in ("department", "iid"):
            run("repeat", seed, mode, 5, [BAG, CYC])
    evaluate("repeat")
    for seed in SEEDS[:5]:
        run("cpu5", seed, "pooled", 1, [XGB], dict(DEFAULT, threads=5))
        run("serial", seed, "department", 5, [BAG], parallel=False)
        run("offline", seed, "department", 5, [BAG], offline=True)
    for root in ["cpu5", "serial", "offline"]:
        evaluate(root)
    for n in (3, 7, 10, 20):
        for seed in SEEDS[:5]:
            for mode in ("department", "iid"):
                run("scale", seed, mode, n, [BAG], dict(DEFAULT, trees=120 // n * n))
    evaluate("scale")
    # One matched alternative per method. Retain validation results only.
    cfg = dict(DEFAULT, lr=0.01, depth=4, rate=0.3, weight=10, **{"lambda": 2})
    for seed in SEEDS[:5]:
        run("alternative", seed, "pooled", 1, [XGB, MLP], cfg)
        run("alternative", seed, "department", 5, [AVG, PROX, BAG, CYC], cfg)
    import json

    rows = []
    for arm in ("primary", "alternative"):
        for f in (WORK / arm).glob("*/*.json"):
            if f.stem == "profile":
                continue
            r = json.loads(f.read_text())
            if r["mode"] == "iid":
                continue
            h = pd.DataFrame(r["history"])
            peak = h.val_ap.idxmax()
            rows.append(
                {
                    "arm": arm,
                    "seed": r["seed"],
                    "method": r["method"],
                    "val_ap": r["val_ap"],
                    "seconds": r["seconds"],
                    "best_step": h.step[peak],
                    "best_ap": h.val_ap[peak],
                    "best_seconds": h.seconds[peak],
                    "ap_at_1s": h.loc[h.seconds <= 1, "val_ap"].tail(1).mean(),
                    "to_ap80": h.loc[h.val_ap >= 0.8, "seconds"].min(),
                    "ap_at_1m_exposures": h.loc[h.exposures <= 1045910, "val_ap"]
                    .tail(1)
                    .mean(),
                }
            )
    pd.DataFrame(rows).to_csv(PUB / "budgets.csv", index=False)


if __name__ == "__main__":
    main()
