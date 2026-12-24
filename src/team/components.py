"""Time primitives on slices of the fitted ensemble, separately from TLS."""

import random

import pandas as pd

from src.security.micro import bench
from src.team.models import C, D, R, tree
from src.team.transport import choose


def run():
    rows = []
    for seed in C["seeds"]:
        model = tree((R / str(seed) / (choose() + ".ubj")).read_bytes())
        data = bytes(model[:1].save_raw(raw_format="json"))
        jobs = [
            "AES-128-GCM",
            "AES-256-GCM",
            "ChaCha20-Poly1305",
            "ML-DSA-65",
            "ML-DSA-87",
            "ECDSA-P256",
            "SLH-DSA-SHA2-192f",
            "ML-KEM-768",
            "ML-KEM-1024",
            "X25519",
            "HQC-192",
        ]
        for i in range(31):
            random.Random(seed + i).shuffle(jobs)
            for method in jobs:
                result = bench(
                    method,
                    i,
                    data
                    if method.startswith(("AES", "Cha", "ML-DSA", "ECDSA", "SLH"))
                    else b"",
                )
                if i:
                    rows.append(dict(seed=seed, **result))
    pd.DataFrame(rows).to_csv(D / "components.csv", index=False)


if __name__ == "__main__":
    run()
