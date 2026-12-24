"""One client update at a time. No path to the pooled training matrix is passed."""

import random
from time import perf_counter

import numpy as np
import torch
from flwr.app import ArrayRecord, ConfigRecord, Message, MetricRecord, RecordDict
from flwr.serverapp.strategy import (
    FedAdam,
    FedAvg,
    FedProx,
    FedXgbBagging,
    FedXgbCyclic,
    FedYogi,
)
from flwr.supercore.task_identity import TaskIdentity
from torch import nn

from src.federated.fedxgb_cyclic.client import decode, encode
from src.federated.simulation import LocalGrid
from src.models.train import fit_tree, network, tree

TREES = {"XGBoost", "FedXgbCyclic", "FedXgbBagging", "FedTree"}
CENTRAL = {"XGBoost", "MLP"}
METHODS = [
    "XGBoost",
    "MLP",
    "FedAvg",
    "FedProx",
    "FedXgbBagging",
    "FedXgbCyclic",
    "FedYogi",
    "FedNova",
    "Autoencoder",
    "FedTree",
]


def make_model(width, c):
    if c["method"] == "Autoencoder":
        return nn.Sequential(
            nn.Linear(width, 12),
            nn.ReLU(),
            nn.Linear(12, 4),
            nn.ReLU(),
            nn.Linear(4, 12),
            nn.ReLU(),
            nn.Linear(12, width),
        )
    return network(width, c)


def neural_step(model, x, y, c, mu):
    # Vanilla SGD makes the step-count normalization exact for the FedNova variant.
    opt = torch.optim.SGD(model.parameters(), lr=c["rate"])
    anchor = [p.detach().clone() for p in model.parameters()] if mu else []
    loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(c["weight"]))
    inputs = torch.from_numpy(x)
    steps = 0
    for ids in torch.randperm(len(x)).split(c["batch"]):
        opt.zero_grad()
        out = model(inputs[ids])
        if c["method"] == "Autoencoder":
            loss = (out - inputs[ids]).square().mean()
        else:
            loss = loss_fn(out.flatten(), torch.from_numpy(y)[ids].float())
        if mu:
            loss = loss + 0.5 * mu * sum(
                (p - ref).square().sum() for p, ref in zip(model.parameters(), anchor)
            )
        loss.backward()
        opt.step()
        steps += 1
    return steps


def nova(initial, updates, sizes, steps):
    """Full participation FedNova for plain SGD, no momentum or proximal term."""
    weights = np.array(sizes, dtype=float) / sum(sizes)
    effective = float(weights @ steps)
    return {
        k: w
        + effective
        * sum(
            float(q / t) * (local[k] - w)
            for q, t, local in zip(weights, steps, updates, strict=True)
        )
        for k, w in initial.items()
    }


def boost(raw, x, y, c):
    bag = c["method"] == "FedXgbBagging"
    # Bagging adds one residual tree per client per round.
    rate = c["rate"] / c["clients"] if bag else c["rate"]
    updated, _ = fit_tree(raw, x, y, dict(c, trees=1, eta=rate))
    if bag:
        model = tree(updated)
        return model[model.num_boosted_rounds() - 1 :].save_raw(raw_format="json")
    return updated


def local(msg, shard, c):
    node = msg.metadata.dst_node_id
    x, y = shard.load(node)
    params = msg.content["arrays"]
    if c["method"] in TREES:
        params = encode(boost(decode(params), x, y, c))
        steps = 1
    else:
        model = make_model(x.shape[1], c)
        model.load_state_dict(params.to_torch_state_dict())
        steps = neural_step(
            model, x, y, c, msg.content["config"].get("proximal-mu", 0.0)
        )
        params = ArrayRecord(model.state_dict())
    metrics = MetricRecord({"num-examples": len(x), "steps": steps})
    return Message(
        content=RecordDict({"arrays": params, "metrics": metrics}), reply_to=msg
    )


def get_strategy(c):
    args = {"min_available_nodes": c["clients"]}
    name = c["method"]
    if name == "FedProx":
        return FedProx(**args, proximal_mu=c["mu"])
    if name == "FedAdam":
        return FedAdam(**args, eta=c["yogi_eta"], eta_l=c["rate"])
    if name == "FedYogi":
        return FedYogi(**args, eta=c["yogi_eta"], eta_l=c["rate"])
    if name == "FedXgbCyclic":
        return FedXgbCyclic(**args)
    if name == "FedXgbBagging":
        return FedXgbBagging(**args)
    return FedAvg(**args)


def combine(strategy, r, params, replies, c):
    if c["method"] != "FedNova":
        return strategy.aggregate_train(r, replies)[0]
    metrics = [m.content["metrics"] for m in replies]
    result = nova(
        params.to_torch_state_dict(),
        [m.content["arrays"].to_torch_state_dict() for m in replies],
        [m["num-examples"] for m in metrics],
        [m["steps"] for m in metrics],
    )
    return ArrayRecord(result)


def train(c, shards, width, observe):
    name = c["method"]
    random.seed(c["seed"])
    torch.manual_seed(c["seed"])
    start = perf_counter()
    is_tree = name in TREES
    model = None if is_tree else make_model(width, c)
    budget = c["tree_budget"] if is_tree else c["epochs"]
    increment = c["clients"] if name == "FedXgbBagging" else 1
    if budget % increment:
        raise ValueError("Tree budget must divide evenly among bagging clients")
    pooled = name in CENTRAL
    if pooled:
        x, y = shards[0].load(0)
        raw = None
    else:
        if set(shards) != set(range(1, c["clients"] + 1)):
            raise ValueError("Invalid federation")
        TaskIdentity.run_id, TaskIdentity.node_id, TaskIdentity.task_id = (
            c["seed"],
            0,
            1,
        )
        grid = LocalGrid(c["clients"])
        strategy = get_strategy(c)
        params = encode(b"") if is_tree else ArrayRecord(model.state_dict())
    seconds = volume = 0
    history = []
    for r in range(1, budget // increment + 1):
        ids = [0]
        if pooled:
            if is_tree:
                raw = boost(raw, x, y, c)
                model = tree(raw)
            else:
                neural_step(model, x, y, c, 0.0)
        else:
            msgs = sorted(
                strategy.configure_train(r, params, ConfigRecord(), grid),
                key=lambda m: m.metadata.dst_node_id,
            )
            ids = [m.metadata.dst_node_id for m in msgs]
            if len(ids) != 1 if name == "FedXgbCyclic" else ids != grid.nodes:
                raise RuntimeError("Invalid selection")
            replies = [local(m, shards[m.metadata.dst_node_id], c) for m in msgs]
            volume += sum(m.content["arrays"].count_bytes() for m in msgs + replies)
            params = combine(strategy, r, params, replies, c)
            if is_tree:
                model = tree(decode(params))
            else:
                model.load_state_dict(params.to_torch_state_dict())
        if is_tree and model.num_boosted_rounds() != r * increment:
            raise RuntimeError("Tree budget mismatch")
        seconds += perf_counter() - start
        history.append(
            dict(
                step=r * increment,
                clients=ids,
                bytes=volume,
                seconds=seconds,
                **observe(model),
            )
        )
        start = perf_counter()
    return model, history


@torch.no_grad()
def predict(model, x, name):
    if name in TREES:
        return model.inplace_predict(x)
    inputs = torch.from_numpy(x)
    scores = model(inputs)
    if name == "Autoencoder":
        return (scores - inputs).square().mean(1).numpy()
    return scores.flatten().sigmoid().numpy()
