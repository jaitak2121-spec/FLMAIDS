"""Employee tier totals from private locked scores. No model fit or policy tuning."""

from types import SimpleNamespace

import numpy as np
import pandas as pd

from src.paper.evaluate import SEEDS, H, P, R, load, locked, proxy, serve


def replay():
    conf = locked()
    f, _, _, test, _ = load()
    users = f.user[test].tolist()
    states = proxy(f)[-test.sum() :]
    days = f.date[test].map(lambda day: day.toordinal()).tolist()
    scenarios = f.scenario.to_numpy()[test]
    y = (scenarios > 0).astype(int)
    ref = pd.read_csv(P / "access.csv").set_index(["seed", "policy"])
    rows = []
    for seed in SEEDS:
        scores = np.load(R / f"score_{seed}.npy")
        params = SimpleNamespace(
            seed=seed, alpha=H["alpha"], **conf["thresholds"]["Selected"][str(seed)]
        )
        logs = []
        for mode in ("E5", "E6"):
            actions = []
            result = serve(
                mode,
                scores,
                users,
                days,
                states,
                params,
                y,
                scenarios,
                decisions=actions,
            )
            for k in [
                "tier1",
                "tier2",
                "tier3",
                "tier4",
                "fp",
                "tp",
                "fn",
                "benign_challenges",
                "challenges",
            ]:
                assert result[k] == ref.loc[(seed, mode), k]
            logs.append(actions)
        assert logs[0] == logs[1]
        tiers = np.array(logs[0])[:, 0]
        for label, i in [("Benign", 0), ("Malicious", 1)]:
            a = tiers[y == i]
            counts = np.bincount(a, minlength=5)
            assert counts[0] == 0 and counts.sum() == len(a)
            rows.append(
                {
                    "seed": seed,
                    "label": label,
                    "days": len(a),
                    **{f"tier{j}": counts[j] for j in range(1, 5)},
                }
            )
        print(seed, "verified", flush=True)
    pd.DataFrame(rows).to_csv(
        "results/07_ewma_and_access_control/tiers.csv", index=False
    )


if __name__ == "__main__":
    replay()
