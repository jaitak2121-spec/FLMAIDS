"""Secondary frozen blend policy replay. No threshold search."""

import numpy as np
import pandas as pd

from src.team.models import C, D, R, load
from src.team.service import proxy, serve


def run():
    f, _, v, t, _ = load()
    lock = pd.read_csv(
        "docs/security/target_validation.csv", converters={"raw": float, "cut": float}
    )
    s = f.scenario.to_numpy()[t]
    y = (s > 0).astype(int)
    users = f.user[t].tolist()
    days = f.date[t].map(lambda a: a.toordinal()).tolist()
    states = proxy(f)[-len(y) :]
    rows = []
    for seed in C["seeds"]:
        frozen = lock[lock.chosen & lock.seed.eq(seed)].iloc[0]
        for arm, policy in [
            ("Blend", "E5"),
            ("Blend", "E6"),
            ("BlendPSK", "resumed_gate"),
        ]:
            p = np.load(R / str(seed) / (arm + "-delivered.npy"))
            np.testing.assert_array_equal(p, np.load(R / str(seed) / "Blend.npz")["p"])
            rows.append(
                dict(
                    arm=arm,
                    **serve(policy, p[v.sum() :], users, days, states, frozen, y, s),
                )
            )
    pd.DataFrame(rows).to_csv(D / "blend_access.csv", index=False)


if __name__ == "__main__":
    run()
