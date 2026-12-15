from time import perf_counter

import numpy as np

from src.models.train import fit_mlp, fit_tree, network, tree


def run(folder, rec, c, boost):
    start = perf_counter()
    with np.load(folder / "central.npz") as d:
        x, y = d["x"], d["y"]
    if boost:
        raw, loss = fit_tree(None, x, y, {**c, "trees": c["trees"] * c["rounds"]})
        model = tree(raw)
    else:
        model = network(rec.width, c)
        loss = fit_mlp(model, x, y, {**c, "epochs": c["epochs"] * c["rounds"]})
    rec.record(start, model, 0, 0, 0, "central", loss)
