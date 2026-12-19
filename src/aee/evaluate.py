"""Replay locked checkpoints and measure access policy on fixed-size synthetic requests."""

import json
from time import perf_counter_ns

import numpy as np
import pandas as pd

from src.aee.channel import Channel, request
from src.aee.study import BAG, CYCLE, PRIVATE, REPORT, SEEDS
from src.evaluation.metrics import score
from src.models.train import tree
from src.unified.run import FRAME, threshold


def measure(scores, cutoff):
    payload = bytes(4096)
    tiers = []
    adaptive = heavy = light = 0
    for j, value in enumerate(scores):
        aad = j.to_bytes(8, "big")
        # Independent, pre-existing session grant per simulated request.
        grant = Channel(1, "existing")
        t = perf_counter_ns()
        tier, actual = request(float(value), cutoff, payload, aad, active=grant)
        elapsed = perf_counter_ns() - t
        tiers.append(tier)
        if tier == 4:
            assert actual is None and not grant.keys
            continue
        assert actual == payload
        t = perf_counter_ns()
        reference = Channel(3, "request").transfer(payload, aad)
        heavy += perf_counter_ns() - t
        assert reference == payload
        t = perf_counter_ns()
        simple = Channel(1, "request").transfer(payload, aad)
        light += perf_counter_ns() - t
        assert simple == payload
        adaptive += elapsed
    n = len(tiers) - tiers.count(4)
    return np.array(tiers), {
        "adaptive_us": adaptive / n / 1000,
        "light_us": light / n / 1000,
        "static_us": heavy / n / 1000,
        "saved_pct": 100 * (1 - adaptive / heavy),
    }


def verify(folder, frame):
    sets = []
    for name in ("train", "val", "test"):
        with np.load(folder / f"{name}.npz") as z:
            subset = frame.iloc[z["idx"]]
            sets.append(set(subset.user))
            np.testing.assert_array_equal(subset.scenario, z["scenario"])
            assert z["x"].shape == (len(subset), 48)
    assert [len(v) for v in sets] == [700, 100, 200] and len(set.union(*sets)) == 1000
    ids = []
    with np.load(folder / "train.npz") as train:
        for i in range(1, 8):
            with np.load(folder / f"site-{i}.npz") as z:
                idx = z["idx"]
                ids.extend(idx)
                positions = np.searchsorted(train["idx"], idx)
                for field in ["x", "y"]:
                    np.testing.assert_array_equal(train[field][positions], z[field])
        np.testing.assert_array_equal(sorted(ids), train["idx"])


def main():
    locks = json.loads((PRIVATE / "locked.json").read_text())
    assert len(locks) == 18
    frame = pd.read_parquet(FRAME, columns=["user", "scenario"])
    matrices = []
    rows = []
    for seed in SEEDS:
        folder = PRIVATE / str(seed)
        verify(folder, frame)
        for r in locks:
            if r["seed"] != seed:
                continue
            method = r["method"]
            n = r["trees"]
            config = {"seed": seed, "method": method, "trees": n}
            path = folder / method / f"{n}.ubj"
            model = tree(path.read_bytes())
            assert model.num_boosted_rounds() == n
            cut = r["threshold"]
            with np.load(folder / "val.npz") as z:
                p = model.inplace_predict(z["x"])
                assert float(threshold(z["y"], p)) == cut
            with np.load(folder / "test.npz") as z:
                p = model.inplace_predict(z["x"])
                y, s = z["y"], z["scenario"]
                users = frame.iloc[z["idx"]].user.to_numpy()
            pred = p >= cut
            metrics = score(y, p, cut)
            caught = len(set(users[pred & (y == 1)]))
            total = len(set(users[y == 1]))
            assert total == 14
            detail = {
                "insiders_detected": caught,
                "insiders": total,
                "model_bytes": path.stat().st_size,
            }
            for k in (1, 2, 3):
                detail[f"n{k}"] = int((s == k).sum())
                detail[f"recall{k}"] = pred[s == k].mean() if (s == k).any() else np.nan
            if method in (BAG, CYCLE):
                tiers, times = measure(p, cut)
                np.testing.assert_array_equal(tiers == 4, pred)
                detail.update(times)
                for label in (0, 1):
                    counts = np.bincount(tiers[y == label], minlength=5)
                    matrices.append(
                        dict(
                            **config,
                            label=label,
                            **{f"T{k}": counts[k] for k in range(1, 5)},
                        )
                    )
                detail.update(
                    benign_t1=(tiers[y == 0] == 1).mean(),
                    malicious_t34=(tiers[y == 1] >= 3).mean(),
                )
            rows.append(
                {
                    **config,
                    **{
                        k: r[k]
                        for k in [
                            "step",
                            "threshold",
                            "val_f1",
                            "val_pr_auc",
                            "seconds",
                            "wire_bytes",
                            "crypto_ms",
                        ]
                    },
                    **metrics,
                    **detail,
                }
            )
            np.savez(folder / method / f"test-{n}.npz", p=p, y=y, scenario=s)
            print(
                seed,
                method,
                n,
                round(metrics["accuracy"], 6),
                round(metrics["f1"], 4),
                caught,
                flush=True,
            )
    df = pd.DataFrame(rows)
    df.to_csv(REPORT / "runs.csv", index=False)
    pd.DataFrame(matrices).to_csv(REPORT / "tiers.csv", index=False)
    stats = df.drop(columns="seed").groupby(["method", "trees"]).agg(["mean", "std"])
    stats.columns = ["_".join(c) for c in stats.columns]
    stats.to_csv(REPORT / "summary.csv")
    print(
        stats[
            [
                "accuracy_mean",
                "precision_mean",
                "recall_mean",
                "f1_mean",
                "f1_std",
                "pr_auc_mean",
                "roc_auc_mean",
                "wire_bytes_mean",
                "crypto_ms_mean",
                "insiders_detected_mean",
            ]
        ]
        .round(5)
        .to_string()
    )


if __name__ == "__main__":
    main()
