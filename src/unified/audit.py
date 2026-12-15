"""Recompute scores and check both candidates before publishing aggregate CSV files."""

import os

os.environ["OMP_NUM_THREADS"] = "1"
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score

from src.evaluation.metrics import score
from src.models.train import tree
from src.unified.learning import CENTRAL, METHODS, TREES, make_model, predict
from src.unified.native import score_native
from src.unified.run import FRAME, ROOT, threshold
from src.unified.split import fingerprint

PUBLIC = Path("docs/daily")
FIELDS = [
    "accuracy",
    "precision",
    "recall",
    "f1",
    "pr_auc",
    "ap",
    "roc_auc",
    "fpr",
    "recall1",
    "recall2",
    "recall3",
    "tn",
    "fp",
    "fn",
    "tp",
    "seconds",
    "bytes",
    "model_bytes",
    "rounds",
    "search_seconds",
    "search_bytes",
    "val_ap",
]


def read(path):
    return json.loads(path.read_text())


def check_partitions(cfg):
    frame = pd.read_parquet(FRAME)
    assert fingerprint(FRAME) == cfg["frame_sha256"]
    base = ROOT / "partitions"
    reference = {}
    summary = []
    for seed in cfg["seeds"]:
        for mode in ["iid", "department"]:
            folder = base / f"{seed}-{mode}"
            info = read(folder / "manifest.json")
            parts = []
            for node in range(1, cfg["clients"] + 1):
                path = folder / f"{node}.npz"
                assert fingerprint(path) == info["shards"][str(node)]["sha256"]
                with np.load(path) as z:
                    ids = z["idx"]
                    assert frame.iloc[ids].user.map(info["users"]).eq(node).all()
                    parts.extend(ids)
                    summary.append(
                        {
                            "seed": seed,
                            "mode": mode,
                            "node": node,
                            "days": len(ids),
                            "positive": int(z["y"].sum()),
                        }
                    )
            if mode == "department":
                assert (
                    frame.user.map(info["users"])
                    .groupby(frame.department)
                    .nunique()
                    .max()
                    == 1
                )
            for name in ["0", "val", "test"]:
                with np.load(folder / f"{name}.npz") as z:
                    if name == "0":
                        assert np.array_equal(sorted(parts), z["idx"])
                        for node in range(1, cfg["clients"] + 1):
                            with np.load(folder / f"{node}.npz") as shard:
                                for field in ["x", "y"]:
                                    np.testing.assert_array_equal(
                                        z[field][shard["idx"]], shard[field]
                                    )
                    for key in z.files:
                        np.testing.assert_array_equal(
                            reference.setdefault((name, key), z[key]), z[key]
                        )
    dates = frame.date
    assert (
        dates.iloc[reference["0", "idx"]].max()
        < dates.iloc[reference["val", "idx"]].min()
    )
    assert (
        dates.iloc[reference["val", "idx"]].max()
        < dates.iloc[reference["test", "idx"]].min()
    )
    return reference, pd.DataFrame(summary)


def replay(run, method, ref, selected):
    """Independently replay each candidate on validation and the winner on test."""
    if method == "FedTree":
        with TemporaryDirectory() as temp:
            path = Path(temp)
            shutil.copyfile(run / "fedtree.model", path / "fedtree.model")
            valid = score_native(path, ref["val", "x"])[0]
            test = score_native(path, ref["test", "x"])[0] if selected else None
            return valid, test
    if method in TREES:
        model = tree((run / "final.ubj").read_bytes())
    else:
        model = make_model(ref["val", "x"].shape[1], read(run / "config.json"))
        model.load_state_dict(
            torch.load(run / "final.pt", map_location="cpu", weights_only=True)
        )
    return predict(model, ref["val", "x"], method), predict(
        model, ref["test", "x"], method
    ) if selected else None


def collect():
    torch.set_num_threads(1)
    cfg = read(ROOT / "protocol.json")
    ref, clients = check_partitions(cfg)
    rows = []
    curves = []
    ids = list(range(1, cfg["clients"] + 1))
    for seed in cfg["seeds"]:
        for method in METHODS:
            for mode in ["pooled"] if method in CENTRAL else ["iid", "department"]:
                folder = ROOT / str(seed) / mode / method
                row = read(folder / "metrics.json")
                assert (row["method"], row["mode"], row["seed"]) == (method, mode, seed)
                assert all(row[k] == v for k, v in read(folder / "locked.json").items())
                choices = {}
                for rate in cfg["rates"]["tree" if method in TREES else "neural"]:
                    run = folder / str(rate)
                    history = pd.read_csv(run / "history.csv")
                    assert history.step.iloc[-1] == (
                        cfg["tree_budget"] if method in TREES else cfg["epochs"]
                    )
                    nodes = history.clients.map(json.loads).tolist()
                    if method == "FedXgbCyclic":
                        assert (
                            sorted(i for group in nodes[: len(ids)] for i in group)
                            == ids
                        )
                        assert all(
                            node == nodes[i % len(ids)] for i, node in enumerate(nodes)
                        )
                    else:
                        assert all(
                            node == ([0] if method in CENTRAL else ids)
                            for node in nodes
                        )
                    if method == "FedTree":
                        config = (run / "training.conf").read_text().splitlines()
                        assert (
                            "partition=0" in config
                            and "data=" + ",".join(f"p{i}.txt" for i in ids) in config
                        )
                    valid, test = replay(run, method, ref, rate == row["rate"])
                    choices[rate] = average_precision_score(ref["val", "y"], valid)
                    np.testing.assert_allclose(
                        choices[rate], history.val_ap.iloc[-1], atol=1e-10
                    )
                    if test is not None:
                        np.testing.assert_allclose(
                            threshold(ref["val", "y"], valid),
                            row["threshold"],
                            atol=1e-8,
                        )
                        with np.load(folder / "predictions.npz") as z:
                            np.testing.assert_allclose(test, z["p"], atol=1e-7)
                    for h in history.itertuples():
                        curves.append(
                            {
                                "method": method,
                                "mode": mode,
                                "seed": seed,
                                "rate": rate,
                                "selected": rate == row["rate"],
                                "step": h.step,
                                "val_ap": h.val_ap,
                            }
                        )
                assert row["rate"] == max(choices, key=choices.get)
                with np.load(folder / "predictions.npz") as z:
                    for key in ["y", "scenario"]:
                        np.testing.assert_array_equal(z[key], ref["test", key])
                    for key, v in score(z["y"], z["p"], row["threshold"]).items():
                        np.testing.assert_allclose(row[key], v)
                    for k in [1, 2, 3]:
                        subset = z["scenario"] == k
                        assert row[f"n{k}"] == subset.sum()
                        np.testing.assert_allclose(
                            row[f"recall{k}"],
                            (z["p"][subset] >= row["threshold"]).mean(),
                        )
                rows.append(row)
    df = pd.DataFrame(rows)
    assert df.groupby(["method", "mode"]).size().eq(len(cfg["seeds"])).all()
    PUBLIC.mkdir(parents=True, exist_ok=True)
    df.to_csv(PUBLIC / "runs.csv", index=False)
    stats = df.groupby(["method", "mode"])[FIELDS].agg(["mean", "std"])
    stats.columns = ["_".join(pair) for pair in stats.columns]
    stats.to_csv(PUBLIC / "summary.csv")
    pd.DataFrame(curves).to_csv(PUBLIC / "validation.csv", index=False)
    clients.to_csv(PUBLIC / "clients.csv", index=False)
    print(len(rows), "selected models verified")


if __name__ == "__main__":
    collect()
