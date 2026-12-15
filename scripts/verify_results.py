"""Check paired holdouts, exact score replay, and cyclic handoffs."""

from pathlib import Path

import numpy as np
import pandas as pd

root = Path("results/main")
repeat = Path("results/repeat")
a, b = [pd.read_csv(d / "comparison.csv") for d in (root, repeat)]
pd.testing.assert_frame_equal(
    a.drop(columns="seconds"), b.drop(columns="seconds"), check_exact=True
)
for seed in a.seed.unique():
    y = np.load(Path("data/processed") / f"{seed}-iid/test.npz")["y"]
    for path in (root / str(seed)).glob("*/scores.npz"):
        scores = np.load(path)
        assert np.array_equal(y, scores["y"])
        if path.parent.name.startswith("fedtree"):
            continue
        assert np.array_equal(
            scores["p"], np.load(repeat / path.relative_to(root))["p"]
        )
        if path.parent.name.startswith("cyclic"):
            runs = pd.read_csv(path.parent / "rounds.csv")
            assert list(runs.up[:-1]) == list(runs.down[1:])
            assert list(runs.clients) == list(runs.clients[:5]) * 4
            assert runs.clients.nunique() == 5
print(f"{len(a)} paired replays passed")
