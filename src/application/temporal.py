"""Independent checkpoint replay for manuscript EWMA and raw AES primitive timings."""

import os
from hashlib import sha256
from time import perf_counter_ns

import numpy as np
import pandas as pd
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from src.application.core import (
    BAG,
    CYC,
    GRID,
    OUT,
    SEEDS,
    clients,
    metrics,
    threshold,
    train,
)
from src.application.study import ensemble, locked
from src.security.policy import trace


def run():
    lock = locked()
    reference = pd.read_csv(OUT / "detection.csv").set_index(["method", "seed"])
    results = []
    timings = []
    for method in [BAG, CYC]:
        ids = lock[method]
        nodes = clients(lock.get("prefix", {}).get(method, "") + GRID[ids[0]][0], True)
        users = pd.concat([n.events.user for n in nodes], ignore_index=True)
        for seed in SEEDS:
            models = [train(nodes, method, i, seed)[0] for i in ids]
            ref = reference.loc[method, seed]
            assert sha256(b"".join(models)).hexdigest() == ref.model_digest
            cut = threshold(*ensemble(nodes, models, "validation"))
            y, p = ensemble(nodes, models, "test")
            assert sha256(p.tobytes()).hexdigest() == ref.prediction_digest
            risk = trace(users, p, cut, 0.25)
            tier = np.searchsorted([0.2, 0.45, 0.7], risk, side="right") + 1
            results.append(
                dict(
                    method=method,
                    seed=seed,
                    raw_cut=cut,
                    policy_cut=0.7,
                    **metrics(y, risk, 0.7),
                    **{
                        f"{key}_t{k}": int(((tier == k) & (y == c)).sum())
                        for k in range(1, 5)
                        for c, key in enumerate(["benign", "malicious"])
                    },
                )
            )
            if method == lock["security_method"]:
                cipher = AESGCM(AESGCM.generate_key(bit_length=256))
                for j, raw in enumerate(models):
                    for i in range(21):
                        nonce = os.urandom(12)
                        aad = f"{seed}-{j}-{i}".encode()
                        t = perf_counter_ns()
                        enc = cipher.encrypt(nonce, raw, aad)
                        mid = perf_counter_ns()
                        clear = cipher.decrypt(nonce, enc, aad)
                        end = perf_counter_ns()
                        assert clear == raw
                        if i:
                            timings.append(
                                {
                                    "seed": seed,
                                    "component": j,
                                    "trial": i,
                                    "model_bytes": len(raw),
                                    "encrypt_us": (mid - t) / 1000,
                                    "decrypt_us": (end - mid) / 1000,
                                }
                            )
            print(method, seed, flush=True)
    pd.DataFrame(results).to_csv(OUT / "temporal.csv", index=False)
    pd.DataFrame(timings).to_csv(OUT / "aes.csv", index=False)


if __name__ == "__main__":
    run()
