"""Run only the approved independent protocol, preserving the earlier benchmark."""

import os

os.environ["OMP_NUM_THREADS"] = "1"
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import average_precision_score, precision_recall_curve

from src.evaluation.metrics import score
from src.unified.learning import CENTRAL, METHODS, TREES, predict, train
from src.unified.native import score_native, train_native
from src.unified.split import fingerprint, prepare

ROOT = Path("results/daily")
FRAME = Path("data/unified/proposal.parquet")


def threshold(y, p):
    precision, recall, levels = precision_recall_curve(y, p)
    f = (
        2
        * precision[:-1]
        * recall[:-1]
        / np.maximum(precision[:-1] + recall[:-1], 1e-15)
    )
    # Ascending thresholds break F1 ties toward greater recall.
    return float(levels[np.argmax(f)])


def evaluate(settings, base, shards, out):
    name = settings["method"]
    pooled = name in CENTRAL
    allowed = {i: s for i, s in shards.items() if (i == 0) == pooled}
    val = np.load(base / "val.npz")
    x, y = val["x"], val["y"]
    choices = []
    for rate in settings["rates"]["tree" if name in TREES else "neural"]:
        folder = out / str(rate)
        folder.mkdir(exist_ok=True, parents=True)
        c = dict(settings, rate=rate)
        (folder / "config.json").write_text(json.dumps(c, indent=2))
        latest = {}

        def observe(model, latest=latest):
            p = model if name == "FedTree" else predict(model, x, name)
            if not np.isfinite(p).all():
                raise ValueError("Nonfinite scores")
            latest["p"] = p
            return {"val_ap": float(average_precision_score(y, p))}

        if name == "FedTree":
            history = train_native(folder, c, allowed, x, observe)
            model = None
            checkpoint = folder / "fedtree.model"
        else:
            model, history = train(c, allowed, x.shape[1], observe)
            if name in TREES:
                checkpoint = folder / "final.ubj"
                model.save_model(checkpoint)
            else:
                checkpoint = folder / "final.pt"
                torch.save(model.state_dict(), checkpoint)
        pd.DataFrame(history).to_csv(folder / "history.csv", index=False)
        choices.append(
            (history[-1], model, folder, rate, latest["p"], checkpoint.stat().st_size)
        )
    last, model, folder, rate, valid, size = max(
        choices, key=lambda choice: choice[0]["val_ap"]
    )
    cutoff = threshold(y, valid)
    record = {
        "method": name,
        "mode": settings["mode"],
        "seed": settings["seed"],
        "rate": rate,
        "threshold": cutoff,
        "val_ap": last["val_ap"],
        "seconds": last["seconds"],
        "bytes": last["bytes"],
        "model_bytes": size,
        "rounds": last.get(
            "exchanges", 0 if pooled else len(pd.read_csv(folder / "history.csv"))
        ),
        "search_seconds": sum(q[0]["seconds"] for q in choices),
        "search_bytes": sum(q[0]["bytes"] for q in choices),
    }
    (out / "locked.json").write_text(json.dumps(record, indent=2))
    # Do not load test scores or labels before the candidate and cutoff are locked.
    with np.load(base / "test.npz") as data:
        x, y, s = data["x"], data["y"], data["scenario"]
    p = score_native(folder, x)[0] if name == "FedTree" else predict(model, x, name)
    if not np.isfinite(p).all():
        raise ValueError("Invalid test scores")
    np.savez(out / "predictions.npz", y=y, p=p, scenario=s)
    record.update(score(y, p, cutoff))
    for k in (1, 2, 3):
        mask = s == k
        record[f"n{k}"] = int(mask.sum())
        record[f"recall{k}"] = float((p[mask] >= cutoff).mean()) if mask.any() else None
    (out / "metrics.json").write_text(json.dumps(record, indent=2))
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=METHODS)
    parser.add_argument("--seeds", nargs="+", type=int)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--config", type=Path, default=Path("configs/daily.json"))
    args = parser.parse_args()
    c = json.loads(args.config.read_text())
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    frame = pd.read_parquet(FRAME)
    args.root.mkdir(parents=True, exist_ok=True)
    frozen = args.root / "protocol.json"
    spec = dict(c, frame_sha256=fingerprint(FRAME))
    if frozen.exists() and json.loads(frozen.read_text()) != spec:
        raise ValueError("Use a fresh output directory for a changed protocol")
    frozen.write_text(json.dumps(spec, indent=2))
    for seed in args.seeds or c["seeds"]:
        for mode in ["iid", "department"]:
            base, shards, weight = prepare(
                frame, c, args.root / "partitions", seed, mode
            )
            for name in args.methods:
                if name in CENTRAL and mode != "iid":
                    continue
                split = "pooled" if name in CENTRAL else mode
                out = args.root / str(seed) / split / name
                if (out / "metrics.json").exists():
                    continue
                # Same unweighted logistic loss across tree implementations.
                w = 1.0 if name in TREES or name == "Autoencoder" else weight
                settings = dict(c, seed=seed, method=name, mode=split, weight=w)
                print("Starting", seed, split, name, flush=True)
                result = evaluate(settings, base, shards, out)
                print(
                    "Completed",
                    seed,
                    split,
                    name,
                    round(result["seconds"], 2),
                    "seconds selected",
                    flush=True,
                )


if __name__ == "__main__":
    main()
