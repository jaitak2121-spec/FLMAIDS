import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from flmaids.metrics import best_balanced_threshold
from src.security.policy import trace
from src.security.target import CONFIGS, PLUS, matrix, metadata
from src.unified.learning import predict
from src.unified.learning import train as neural
from src.unified.native import score_native, train_native
from src.unified.split import Shard, assign, fingerprint
from src.validation.bench import BAG, DEFAULT, FRAME, metrics, threshold, train, tree

C = json.loads(Path("configs/team.json").read_text())
D = Path("docs/team")
R = Path("results/team")


def load():
    f = pd.read_parquet(FRAME)
    assert not f.duplicated(["date", "user"]).any() and f.date.is_monotonic_increasing
    tr = f.date.lt(C["validation"]).to_numpy()
    te = f.date.ge(C["test"]).to_numpy()
    va = ~(tr | te)
    assert (tr.sum(), va.sum(), te.sum()) == (209182, 37241, 84029)
    x = matrix(f)
    return f, tr, va, te, [x[:, :48].copy(), x, metadata(f, x)]


def sites(f, tr, seed):
    node = f.user.map(
        assign(f.loc[tr, ["user", "department"]], seed, C["mode"], C["clients"])
    )
    ids = [np.flatnonzero(tr & node.eq(i)) for i in range(1, C["clients"] + 1)]
    np.testing.assert_array_equal(np.sort(np.concatenate(ids)), np.flatnonzero(tr))
    return ids


def config(name, y):
    c = dict(
        DEFAULT,
        trees=C["tree_budget"],
        depth=C["depth"],
        weight=C["weight"],
        rate=C["rate"],
    )
    if name == "Krish":
        k = C["krish"]
        c.update(
            depth=k["depth"],
            rate=k["rate"],
            weight=float(np.sqrt((len(y) - y.sum()) / y.sum())),
            sampling={a: k[a] for a in ["subsample", "colsample_bytree"]},
        )
    elif name in {**CONFIGS, **PLUS}:
        c["depth"], c["weight"], c["trees"] = {**CONFIGS, **PLUS}[name]
    return c


def run(subset=None, skip_native=False):
    torch.set_num_threads(1)
    f, tr, v, _t, xs = load()
    s = f.scenario.to_numpy()
    y = (s > 0).astype("int32")
    for seed in subset or C["seeds"]:
        ids = sites(f, tr, seed)
        folder = R / str(seed)
        folder.mkdir(exist_ok=True)
        for name in [
            BAG,
            "Krish",
            "XGBoost",
            "FedXgbCyclic",
            "MLP",
            "FedAvg",
            "FedProx",
            "FedAdam",
            "FedNova",
            "FedYogi",
            "Autoencoder",
            "BenignAE",
            "FedTree",
            *CONFIGS,
            *PLUS,
        ]:
            file = folder / (name + ".npz")
            if file.exists() or (skip_native and name == "FedTree"):
                continue
            print(seed, name, flush=True)
            x = xs[1 if name in CONFIGS else 2 if name in PLUS else 0]
            if name in ["MLP", "XGBoost"]:
                parts = {0: np.flatnonzero(tr)}
            else:
                parts = dict(enumerate(ids, 1))
            if name in ["XGBoost", "FedXgbCyclic", BAG, "Krish", *CONFIGS, *PLUS]:
                cfg = config(name, y[tr])
                raw, _, m = train(
                    name if name in ["XGBoost", "FedXgbCyclic"] else BAG,
                    [(x[i], y[i]) for i in parts.values()],
                    (x[v], y[v]),
                    seed,
                    cfg,
                )
                (folder / (name + ".ubj")).write_bytes(raw)
                p = tree(raw).inplace_predict(x[~tr])
                sec, volume, size = m["seconds"], m["payload"], len(raw)
            else:
                shards = {}
                for j, i in parts.items():
                    if name == "BenignAE":
                        i = i[y[i] == 0]
                    path = folder / f"site{j}.npz"
                    np.savez(path, x=x[i], y=y[i])
                    shards[j] = Shard(j, path, fingerprint(path), len(i))
                cfg = dict(
                    C,
                    method="Autoencoder" if name == "BenignAE" else name,
                    seed=seed,
                    weight=float(np.sqrt((tr.sum() - y[tr].sum()) / y[tr].sum())),
                    rate=C["rate"] if name == "FedTree" else C["neural_rate"],
                )
                if name == "FedTree":
                    h = train_native(folder, cfg, shards, x[v], lambda _: {})
                    p = score_native(folder, x[~tr])[-1]
                    size = (folder / "fedtree.model").stat().st_size
                else:
                    model, h = neural(cfg, shards, x.shape[1], lambda _: {})
                    p = predict(model, x[~tr], cfg["method"])
                    size = sum(a.numel() * a.element_size() for a in model.parameters())
                sec, volume = h[-1]["seconds"], h[-1]["bytes"]
            assert np.isfinite(p).all()
            np.savez(file, p=p, seconds=sec, volume=volume, size=size)
        records = [np.load(folder / (k + ".npz")) for k in [BAG, *CONFIGS, *PLUS]]
        np.savez(
            folder / "Blend.npz",
            p=np.mean([a["p"] for a in records], axis=0),
            **{
                k: sum(float(a[k]) for a in records)
                for k in ["seconds", "volume", "size"]
            },
        )
    if subset is None:
        summarize()


def summarize():
    f, _tr, v, t, _ = load()
    s = f.scenario.to_numpy()
    y = (s > 0).astype(int)
    rows = []
    for seed in C["seeds"]:
        for file in sorted((R / str(seed)).glob("*.npz")):
            name = file.stem
            if name.startswith("site"):
                continue
            z = np.load(file)
            a, b = np.split(z["p"], [v.sum()])
            if name in ["Autoencoder", "BenignAE"]:
                scale = max(a.max(), 1e-9)
                a, b = np.clip(a / scale, 0, 1), np.clip(b / scale, 0, 1)
            raw = threshold(y[v], a)
            for kind in ["raw", "EWMA"]:
                va, te = (
                    (a, b)
                    if kind == "raw"
                    else [
                        trace(f.user[m], p, float(np.clip(raw, 1e-8, 1)), C["alpha"])
                        for m, p in [(v, a), (t, b)]
                    ]
                )
                for rule, cut in [
                    ("F1", threshold(y[v], va)),
                    ("TNR97", best_balanced_threshold(y[v], va, C["specificity"])),
                ]:
                    val = metrics(y[v], va, cut, s[v])
                    rows.append(
                        dict(
                            seed=seed,
                            model=name,
                            score=kind,
                            rule=rule,
                            threshold=cut,
                            seconds=float(z["seconds"]),
                            payload_mb=float(z["volume"]) / 1e6,
                            model_bytes=int(z["size"]),
                            val_balanced=val["balanced"],
                            val_precision=val["precision"],
                            val_f1=val["f1"],
                            val_ap=val["ap"],
                            **metrics(y[t], te, cut, s[t]),
                        )
                    )
    pd.DataFrame(rows).to_csv(D / "models.csv", index=False)


if __name__ == "__main__":
    run()
