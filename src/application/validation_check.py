"""One pre-specified sensitivity check on existing validation months only.

Run from the project root. Only aggregate rows go to stdout. The published
November/December metrics, detector and access policy are never updated.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.application.core import BAG, CYC, clients, metrics, threshold, train
from src.application.release import OPTIONS, spec
from src.application.study import ensemble
from src.departments.generate import DATA, TEST, VALID

RELEASE = Path("results/18_release")


def supported_score(user, score):
    """Preserve spikes and support moderate scores following stronger evidence."""
    previous = pd.Series(score).groupby(user, sort=False).shift().fillna(0).to_numpy()
    return np.maximum(score, np.sqrt(score * previous))


def run():
    lock = json.loads((RELEASE / "lock.json").read_text())
    if lock["options"] != list(map(list, OPTIONS)):
        raise ValueError("Release grid mismatch")
    rows = []
    for method in (BAG, CYC):
        nodes = clients(lock["kinds"][method])
        calendars = []
        for node in nodes:
            if set(node.windows) != {"validation"}:
                raise ValueError("Unexpected window")
            c = pd.read_csv(DATA / f"{node.name}.csv", usecols=["user", "date"])
            c = c.loc[(c.date >= VALID) & (c.date < TEST)]
            if not c.date.is_monotonic_increasing or len(c) != len(
                node.windows["validation"][1]
            ):
                raise ValueError("Invalid local day order")
            calendars.append(c)
        calendar = pd.concat(calendars, ignore_index=True)
        sep = (calendar.date < "2025-10-01").to_numpy()
        for seed in (211, 223):
            models = [
                train(nodes, method, i, seed, settings=spec(method, i))[0]
                for i in lock[method]
            ]
            y, p = ensemble(nodes, models, "validation")
            for rule, score in [
                ("raw", p),
                ("prior_support", supported_score(calendar.user, p)),
            ]:
                cut = threshold(y[sep], score[sep])
                rows.append(
                    {
                        "method": method,
                        "seed": seed,
                        "rule": rule,
                        "sep_n": int(sep.sum()),
                        "sep_pos": int(y[sep].sum()),
                        "cut": cut,
                        "oct_n": int((~sep).sum()),
                        **metrics(y[~sep], score[~sep], cut),
                    }
                )
    pd.DataFrame(rows).to_csv(sys.stdout, index=False)


if __name__ == "__main__":
    run()
