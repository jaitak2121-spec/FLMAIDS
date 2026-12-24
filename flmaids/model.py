"""Neural models (MLP & Autoencoder) + local FL training routines (Focal Loss / Proximal term)."""
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader, TensorDataset


class MLP(nn.Module):
    """Multi-Layer Perceptron without BatchNorm (BatchNorm stats drift badly under non-IID FL)."""

    def __init__(self, in_dim, hidden=(128, 64), dropout=0.2):
        super().__init__()
        layers, d = [], in_dim
        for h in hidden:
            layers += [nn.Linear(d, h), nn.LayerNorm(h), nn.ReLU(), nn.Dropout(dropout)]
            d = h
        layers.append(nn.Linear(d, 1))
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x).squeeze(-1)


class BehavioralAutoencoder(nn.Module):
    """Unsupervised autoencoder for zero-insider clients (anomalies => high reconstruction error)."""

    def __init__(self, in_dim, hidden=(64, 24)):
        super().__init__()
        h1, bottleneck = hidden[0], hidden[-1]
        self.encoder = nn.Sequential(nn.Linear(in_dim, h1), nn.ReLU(), nn.Linear(h1, bottleneck), nn.ReLU())
        self.decoder = nn.Sequential(nn.Linear(bottleneck, h1), nn.ReLU(), nn.Linear(h1, in_dim))

    def forward(self, x):
        return self.decoder(self.encoder(x))


class BinaryFocalLoss(nn.Module):
    """Focal Loss for extreme CERT r4.2 imbalance; safe even on clients with 0 positive samples."""

    def __init__(self, alpha=0.90, gamma=2.0):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma

    def forward(self, logits, targets):
        bce = F.binary_cross_entropy_with_logits(logits, targets, reduction="none")
        probs = torch.sigmoid(logits)
        p_t = probs * targets + (1.0 - probs) * (1.0 - targets)
        alpha_t = self.alpha * targets + (1.0 - self.alpha) * (1.0 - targets)
        loss = alpha_t * ((1.0 - p_t).clamp(min=1e-6) ** self.gamma) * bce
        return loss.mean()


def get_weights(model):
    return [v.detach().cpu().numpy().copy() for v in model.state_dict().values()]


def set_weights(model, weights):
    sd = model.state_dict()
    model.load_state_dict({k: torch.tensor(w, dtype=sd[k].dtype) for k, w in zip(sd.keys(), weights)}, strict=True)


def train_local(model, X, y, epochs, batch_size, lr, mu=0.0, loss_type="focal",
                focal_alpha=0.90, focal_gamma=2.0, global_pos_weight=15.0, device="cpu", seed=0):
    """Run E local epochs on a client. Returns (mean_loss, num_gradient_steps)."""
    g = torch.Generator().manual_seed(seed)
    dl = DataLoader(TensorDataset(torch.from_numpy(X), torch.from_numpy(y)),
                    batch_size=batch_size, shuffle=True, generator=g)
    model.to(device).train()
    global_params = [p.detach().clone() for p in model.parameters()]
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    if loss_type == "focal":
        lossf = BinaryFocalLoss(alpha=focal_alpha, gamma=focal_gamma)
    else:
        lossf = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(float(global_pos_weight), device=device))

    total, n, steps = 0.0, 0, 0
    for _ in range(epochs):
        for xb, yb in dl:
            xb, yb = xb.to(device), yb.to(device)
            opt.zero_grad()
            loss = lossf(model(xb), yb)
            if mu > 0.0:
                prox = sum(((p - g0) ** 2).sum() for p, g0 in zip(model.parameters(), global_params))
                loss = loss + (mu / 2.0) * prox
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            opt.step()
            total += loss.item() * len(yb)
            n += len(yb)
            steps += 1
    return total / max(n, 1), max(steps, 1)


def train_local_autoencoder(model, X_benign, epochs, batch_size, lr, mu=0.05, device="cpu", seed=0):
    """Train autoencoder locally on normal/majority behavior with FedProx stabilization."""
    g = torch.Generator().manual_seed(seed)
    dl = DataLoader(TensorDataset(torch.from_numpy(X_benign)), batch_size=batch_size, shuffle=True, generator=g)
    model.to(device).train()
    global_params = [p.detach().clone() for p in model.parameters()]
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    total, n = 0.0, 0
    for _ in range(epochs):
        for (xb,) in dl:
            xb = xb.to(device)
            opt.zero_grad()
            recon = model(xb)
            loss = F.mse_loss(recon, xb)
            if mu > 0.0:
                loss = loss + (mu / 2.0) * sum(((p - g0) ** 2).sum() for p, g0 in zip(model.parameters(), global_params))
            loss.backward()
            opt.step()
            total += loss.item() * len(xb)
            n += len(xb)
    return total / max(n, 1)


@torch.no_grad()
def predict(model, X, device="cpu", batch=8192):
    model.to(device).eval()
    out = [torch.sigmoid(model(torch.from_numpy(X[i:i + batch]).to(device))).cpu().numpy()
           for i in range(0, len(X), batch)]
    return np.concatenate(out) if out else np.array([])


@torch.no_grad()
def anomaly_score_autoencoder(model, X, scale_ref=None, device="cpu", batch=8192):
    """Return normalized [0, 1] anomaly probability from per-sample reconstruction MSE."""
    model.to(device).eval()
    errs = []
    for i in range(0, len(X), batch):
        xb = torch.from_numpy(X[i:i + batch]).to(device)
        mse = ((model(xb) - xb) ** 2).mean(dim=1).cpu().numpy()
        errs.append(mse)
    raw = np.concatenate(errs) if errs else np.array([])
    ref = scale_ref if scale_ref is not None else np.percentile(raw, 99) + 1e-8
    # Map MSE smoothly into [0, 1) probability-like score
    probs = 1.0 - np.exp(-raw / max(float(ref), 1e-8))
    return probs.astype(np.float32), float(ref)
