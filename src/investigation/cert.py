"""Replay the matched CERT study for curves. Do not retune the published detector."""

import os
from pathlib import Path

import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

from src.application import cert_comparison


def curves(y, p, method, seed):
    precision, recall, _ = precision_recall_curve(y, p, drop_intermediate=True)
    fp, tp, _ = roc_curve(y, p)
    for k, x, z in [("PR", recall, precision), ("ROC", fp, tp)]:
        yield from ((method, seed, k, u, v) for u, v in zip(x, z, strict=True))


def run():
    dest = Path(os.environ["FLMAIDS_OUTPUT"])
    points = []

    def record(method, seed, y, p):
        points.extend(curves(y, p, method, seed))

    cert_comparison.run(observer=record)
    ref = pd.read_csv("results/18_release/cert.csv")
    d = pd.read_csv(dest / "cert.csv")
    stable = ref.columns.difference(
        ["train_s", "infer_ms", "peak_rss_mb", "delta_rss_mb"]
    )
    pd.testing.assert_frame_equal(ref[stable], d[stable], check_exact=True)
    pd.DataFrame(points, columns=["method", "seed", "curve", "x", "y"]).to_csv(
        dest / "cert_curves.csv", index=False, mode="x"
    )
    print("Matched all 20 frozen rows.")


if __name__ == "__main__":
    run()
