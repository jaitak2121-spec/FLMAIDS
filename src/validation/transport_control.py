"""Disable local channel wrappers in a temporary seven-site replay."""

import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
import pandas as pd

from src.aee import study
from src.validation.audit import PUB


class Plain:
    def __init__(self, *args):
        self.sent = self.received = self.ns = 0

    def seal(self, payload, context):
        self.sent += 1
        return payload

    def open(self, packet, context):
        self.received += 1
        return packet

    def revoke(self):
        pass


def main():
    records = []
    for seed in study.SEEDS:
        src = study.PRIVATE / str(seed)
        with TemporaryDirectory() as tmp, patch.object(study, "Channel", Plain):
            folder = Path(tmp)
            shutil.copy(src / "val.npz", folder)
            shards = {}
            for i in range(1, 8):
                path = src / f"site-{i}.npz"
                with np.load(path) as z:
                    shards[i] = study.Shard(
                        i, path, study.fingerprint(path), len(z["y"])
                    )
            for m in (study.BAG, study.CYCLE):
                rows = study.fit(folder, seed, m, shards)
                with np.load(src / "test.npz") as z:
                    for r in rows:
                        k = r["trees"]
                        if k not in study.SIZES:
                            continue
                        model = study.tree((folder / m / f"{k}.ubj").read_bytes())
                        p = model.inplace_predict(z["x"])
                        with np.load(src / m / f"test-{k}.npz") as saved:
                            delta = float(np.max(abs(saved["p"] - p)))
                        records.append(
                            {
                                "method": m,
                                "seed": seed,
                                "trees": k,
                                "max_abs_score_change": delta,
                                "plain_bytes": r["wire_bytes"],
                                "plain_seconds": r["seconds"],
                            }
                        )
    pd.DataFrame(records).to_csv(PUB / "channel_control.csv", index=False)


if __name__ == "__main__":
    main()
