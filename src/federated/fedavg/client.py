from flwr.app import ArrayRecord

from src.models.train import fit_mlp, network


def decode(arrays, width, c):
    model = network(width, c)
    model.load_state_dict(arrays.to_torch_state_dict())
    return model


def update(arrays, x, y, c):
    model = decode(arrays, x.shape[1], c)
    loss = fit_mlp(model, x, y, c)
    return ArrayRecord(model.state_dict()), loss
