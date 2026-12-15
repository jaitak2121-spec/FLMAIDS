import numpy as np
import torch
import xgboost as xgb
from torch import nn


def network(width, c):
    layers = []
    for size in c["hidden"]:
        layers.extend([nn.Linear(width, size), nn.ReLU()])
        width = size
    return nn.Sequential(*layers, nn.Linear(width, 1))


def fit_mlp(model, x, y, c):
    optimizer = torch.optim.Adam(model.parameters(), lr=c["lr"])
    criterion = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(c["weight"]))
    inputs, labels = torch.from_numpy(x), torch.from_numpy(y).float()
    model.train()
    losses = []
    for _ in range(c["epochs"]):
        for ids in torch.randperm(len(y)).split(c["batch"]):
            optimizer.zero_grad()
            loss = criterion(model(inputs[ids]).flatten(), labels[ids])
            loss.backward()
            optimizer.step()
            losses.append(loss.item())
    return float(np.mean(losses))


def fit_tree(raw, x, y, c):
    params = {
        "objective": "binary:logistic",
        "base_score": 0.5,
        "scale_pos_weight": c["weight"],
        "eta": c["eta"],
        "max_depth": c["depth"],
        "tree_method": "hist",
        "nthread": 1,
        "seed": c["seed"],
    }
    data = xgb.DMatrix(x, label=y, nthread=1)
    history = {}
    model = xgb.train(
        params,
        data,
        num_boost_round=c["trees"],
        xgb_model=bytearray(raw) if raw else None,
        evals=[(data, "local")],
        evals_result=history,
        verbose_eval=False,
    )
    return model.save_raw(raw_format="ubj"), history["local"]["logloss"][-1]


def tree(raw):
    model = xgb.Booster(params={"nthread": 1})
    model.load_model(bytearray(raw))
    return model
