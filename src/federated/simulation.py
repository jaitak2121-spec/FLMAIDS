"""In-process transport for the Flower Message API. No RPC or Ray workers."""

import random
from time import perf_counter

import numpy as np
from flwr.app import ArrayRecord, ConfigRecord, Message, MetricRecord, RecordDict
from flwr.serverapp.strategy import FedAvg, FedXgbCyclic

from src.federated.fedavg import client as avg
from src.federated.fedxgb_cyclic import client as cyclic
from src.models.train import network, tree


class LocalGrid:
    def __init__(self, n):
        self.nodes = list(range(1, n + 1))

    def get_node_ids(self):
        return self.nodes


def reply(msg, path, update, c):
    with np.load(path) as data:
        y = data["y"]
        arrays, loss = update(msg.content["arrays"], data["x"], y, c)
    metrics = MetricRecord({"num-examples": len(y), "loss": loss})
    return Message(
        content=RecordDict({"arrays": arrays, "metrics": metrics}), reply_to=msg
    )


def run(folder, rec, c, boost):
    # Supply the context normally initialized by the Flower runtime.
    from flwr.supercore.task_identity import TaskIdentity

    TaskIdentity.run_id, TaskIdentity.node_id, TaskIdentity.task_id = c["seed"], 0, 1
    grid = LocalGrid(c["clients"])
    start = perf_counter()
    random.seed(c["seed"])
    if boost:
        strategy = FedXgbCyclic(min_available_nodes=c["clients"])
        arrays = cyclic.encode(b"")
        update = cyclic.update
    else:
        strategy = FedAvg(min_available_nodes=c["clients"])
        arrays = ArrayRecord(network(rec.width, c).state_dict())
        update = avg.update
    for r in range(1, c["rounds"] + 1):
        messages = sorted(
            strategy.configure_train(r, arrays, ConfigRecord(), grid),
            key=lambda msg: msg.metadata.dst_node_id,
        )
        ids = [m.metadata.dst_node_id for m in messages]
        assert len(ids) == (1 if boost else c["clients"])
        down = sum(m.content["arrays"].count_bytes() for m in messages)
        replies = [
            reply(msg, folder / f"{node}.npz", update, c)
            for msg, node in zip(messages, ids)
        ]
        up = sum(m.content["arrays"].count_bytes() for m in replies)
        arrays, metrics = strategy.aggregate_train(r, replies)
        model = (
            tree(cyclic.decode(arrays)) if boost else avg.decode(arrays, rec.width, c)
        )
        rec.record(start, model, r, up, down, ",".join(map(str, ids)), metrics["loss"])
        start = perf_counter()
