import numpy as np
from flwr.app import ArrayRecord

from src.models.train import fit_tree, tree


def encode(raw):
    return ArrayRecord([np.frombuffer(raw, dtype=np.uint8)])


def decode(arrays):
    return arrays.to_numpy_ndarrays()[0].tobytes()


def update(arrays, x, y, c):
    incoming = decode(arrays)
    raw, loss = fit_tree(incoming, x, y, c)
    before = tree(incoming).num_boosted_rounds() if incoming else 0
    assert tree(raw).num_boosted_rounds() == before + c["trees"]
    return encode(raw), loss
