"""Cost of contributor envelopes using the unmodified PR provider."""

import random
from time import perf_counter_ns

import pandas as pd
from flmaids.aee import AdaptiveEncryptionEngine

from src.security.access import Gate


def main():
    legacy = AdaptiveEncryptionEngine()
    g = Gate()
    body = bytes(4096)
    rows = []
    for i in range(301):
        order = [1, 2, 3, 4]
        random.Random(i).shuffle(order)
        for level in order:
            aad = i.to_bytes(8, "big")
            if level == 4:
                g.mock_approval("test", "demo", i, i)
                t = perf_counter_ns()
                recovered = g.request("test", "demo", i, i, 3, body)
            else:
                t = perf_counter_ns()
                packet, _ = legacy.encrypt_payload(body, level, str(level), aad)
                recovered, _ = legacy.decrypt_payload(packet, str(level), aad)
            delta = perf_counter_ns() - t
            assert body == recovered
            if i:
                rows.append(
                    (
                        i,
                        ["cached", "derived", "cascade", "revised_step"][level - 1],
                        delta / 1000,
                    )
                )
    pd.DataFrame(rows, columns=["trial", "method", "total_us"]).to_csv(
        "docs/security/cascade.csv", index=False
    )


if __name__ == "__main__":
    main()
