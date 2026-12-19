"""Neural Federated Learning strategies for CERT r4.2 (FLMAIDS):

  1. FedAvg          (McMahan et al., AISTATS 2017) - sample-weighted model average
  2. FedProx         (Li et al., MLSys 2020)        - proximal term mu curbs non-IID drift
  3. FedYogi/FedAdam (Reddi et al., ICLR 2021)      - adaptive server momentum for rare positives
  4. FedNova         (Wang et al., NeurIPS 2020)    - step-normalized updates for quantity skew
  5. FedAutoencoder  (Unsupervised FL)              - learns only from benign traffic (0-insider safe)
  6. Centralized MLP (Reference neural baseline)    - isolates model-family gap vs FL gap
"""
import argparse
import json
import time

import numpy as np
import torch

from . import config as C
from .access_control import causal_risk_probs
from .data import partition, prepare
from .metrics import best_balanced_threshold, best_threshold, evaluate
from .model import (
    MLP,
    BehavioralAutoencoder,
    anomaly_score_autoencoder,
    get_weights,
    predict,
    set_weights,
    train_local,
    train_local_autoencoder,
)


def aggregate_fedavg(results):
    """w_{t+1} = sum_k (n_k / n_total) * w_k."""
    total = sum(n for _, n, _ in results)
    return [sum(w[i] * (n / total) for w, n, _ in results) for i in range(len(results[0][0]))]


def aggregate_fednova(gw, results):
    """Wang et al. (NeurIPS 2020): normalize each client's delta by its local steps tau_k.

    w_{t+1} = w_t + tau_eff * sum_k p_k * (w_k - w_t) / tau_k, where tau_eff = sum_k p_k * tau_k.
    Prevents large benign departments (high tau_k) from drowning out small departments (IT Admin).
    """
    total = sum(n for _, n, _ in results)
    p = [n / total for _, n, _ in results]
    taus = [tau for _, _, tau in results]
    tau_eff = sum(pk * tk for pk, tk in zip(p, taus))
    new_w = []
    for i in range(len(gw)):
        norm_delta = sum(pk * ((w[i] - gw[i]) / max(tk, 1)) for (w, _, tk), pk in zip(results, p))
        new_w.append(gw[i] + tau_eff * norm_delta)
    return new_w


class ServerAdaptiveOpt:
    """Server-side FedAdam / FedYogi optimizer (Reddi et al., ICLR 2021)."""

    def __init__(self, init_weights, mode="fedyogi", lr=0.05, beta1=0.9, beta2=0.99, tau=1e-3):
        self.mode = mode
        self.lr = lr
        self.b1 = beta1
        self.b2 = beta2
        self.tau = tau
        self.m = [np.zeros_like(w, dtype=np.float64) for w in init_weights]
        self.v = [np.full_like(w, tau ** 2, dtype=np.float64) for w in init_weights]

    def step(self, gw, avg_w):
        new_w = []
        for i in range(len(gw)):
            delta = avg_w[i].astype(np.float64) - gw[i].astype(np.float64)
            self.m[i] = self.b1 * self.m[i] + (1.0 - self.b1) * delta
            d2 = delta ** 2
            if self.mode == "fedyogi":
                self.v[i] = self.v[i] - (1.0 - self.b2) * d2 * np.sign(self.v[i] - d2)
            else:  # fedadam
                self.v[i] = self.b2 * self.v[i] + (1.0 - self.b2) * d2
            updated = gw[i].astype(np.float64) + self.lr * self.m[i] / (np.sqrt(np.maximum(self.v[i], 1e-16)) + self.tau)
            new_w.append(updated.astype(gw[i].dtype))
        return new_w


def run(data=None, cfg=None, save=True, verbose=True):
    cfg = {**C.FL, **(cfg or {})}
    strat = cfg.get("strategy", "fedprox").lower()
    torch.manual_seed(C.SEED)
    rng = np.random.default_rng(C.SEED)

    d = data or prepare()
    Xtr, ytr, dtr = d["train"]["X"], d["train"]["y"], d["train"]["df"]
    parts = partition(dtr, cfg["partition"], cfg["num_clients"], cfg["dirichlet_alpha"])
    clients = [dict(X=Xtr[ix], y=ytr[ix], n=len(ix)) for ix in parts]

    if verbose:
        print(f"[FL-MLP:{strat}] {len(clients)} Data Owners | sizes={[c['n'] for c in clients]} | "
              f"positives={[int(c['y'].sum()) for c in clients]}")

    mu = cfg["proximal_mu"] if strat in ("fedprox", "fedyogi", "fedadam") else 0.0
    gmodel = MLP(Xtr.shape[1], cfg["hidden"], cfg["dropout"])
    gw = get_weights(gmodel)
    srv_opt = ServerAdaptiveOpt(gw, mode=strat, lr=cfg["server_lr"], tau=cfg["server_tau"]) if strat in ("fedyogi", "fedadam") else None

    history, best = [], (-1.0, [w.copy() for w in gw], 0)
    n_params = sum(w.size for w in gw)
    t0 = time.time()

    for rnd in range(1, cfg["rounds"] + 1):
        m = max(int(round(cfg["fraction_fit"] * len(clients))), 1)
        sel = rng.choice(len(clients), m, replace=False)
        results, losses = [], []
        for k in sel:
            c = clients[k]
            local = MLP(Xtr.shape[1], cfg["hidden"], cfg["dropout"])
            set_weights(local, gw)
            loss, steps = train_local(
                local, c["X"], c["y"],
                epochs=cfg["local_epochs"], batch_size=cfg["batch_size"], lr=cfg["lr"],
                mu=mu, loss_type=cfg["loss_type"],
                focal_alpha=cfg["focal_alpha"], focal_gamma=cfg["focal_gamma"],
                global_pos_weight=cfg["global_pos_weight"],
                seed=C.SEED + rnd * 31 + int(k),
            )
            losses.append(loss)
            results.append((get_weights(local), c["n"], steps))

        if strat == "fednova":
            gw = aggregate_fednova(gw, results)
        elif srv_opt is not None:
            avg_w = aggregate_fedavg(results)
            gw = srv_opt.step(gw, avg_w)
        else:
            gw = aggregate_fedavg(results)

        set_weights(gmodel, gw)
        pv = predict(gmodel, d["val"]["X"])
        vm = evaluate(d["val"]["y"], pv, best_threshold(d["val"]["y"], pv))
        history.append(dict(round=rnd, train_loss=float(np.mean(losses)),
                            val_pr_auc=vm["pr_auc"], val_roc_auc=vm["roc_auc"], val_f1=vm["f1"]))
        score = vm["pr_auc"] if not np.isnan(vm["pr_auc"]) else -vm["fpr"]
        if score > best[0]:
            best = (score, [w.copy() for w in gw], rnd)
        if verbose and (rnd % 10 == 0 or rnd == 1 or rnd == cfg["rounds"]):
            print(f"  round {rnd:2d}/{cfg['rounds']} | loss {history[-1]['train_loss']:.4f} | "
                  f"val PR-AUC {vm['pr_auc']:.4f} | val F1 {vm['f1']:.4f}")

    train_time = time.time() - t0
    set_weights(gmodel, best[1])
    pv_raw = predict(gmodel, d["val"]["X"])
    pt_raw = predict(gmodel, d["test"]["X"])
    raw_thr = best_threshold(d["val"]["y"], pv_raw)
    sv = causal_risk_probs(d["val"]["df"], pv_raw, thr=raw_thr)
    st = causal_risk_probs(d["test"]["df"], pt_raw, thr=raw_thr)
    thr = best_threshold(d["val"]["y"], sv)
    bal_thr = best_balanced_threshold(d["val"]["y"], sv)
    res = evaluate(d["test"]["y"], st, thr, d["test"]["df"], bal_thr=bal_thr)
    res.update(
        model=f"FL-MLP ({strat.upper()})",
        strategy=strat,
        partition=cfg["partition"],
        raw_threshold=raw_thr,
        best_round=best[2],
        train_time_s=round(train_time, 1),
        comm_MB_total=round(2 * n_params * 4 * len(clients) * cfg["rounds"] * cfg["fraction_fit"] / 1e6, 2),
    )
    if save:
        C.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        tag = f"fl_mlp_{strat}_{cfg['partition']}"
        np.save(C.RESULTS_DIR / f"{tag}_test_scores.npy", st)
        (C.RESULTS_DIR / f"{tag}_metrics.json").write_text(json.dumps(res, indent=2, default=str))
    return res, st, history


def run_centralized_mlp(data=None, cfg=None, epochs=30, verbose=True):
    """Centralized MLP reference to separate Neural-vs-Tree gap from Federated-vs-Centralized gap."""
    cfg = {**C.FL, **(cfg or {})}
    torch.manual_seed(C.SEED)
    d = data or prepare()
    model = MLP(d["train"]["X"].shape[1], cfg["hidden"], cfg["dropout"])
    best = (-1.0, get_weights(model))
    t0 = time.time()
    for ep in range(1, epochs + 1):
        train_local(
            model, d["train"]["X"], d["train"]["y"],
            epochs=1, batch_size=cfg["batch_size"], lr=cfg["lr"], mu=0.0,
            loss_type=cfg["loss_type"], focal_alpha=cfg["focal_alpha"], focal_gamma=cfg["focal_gamma"],
            seed=C.SEED + ep,
        )
        pv = predict(model, d["val"]["X"])
        vm = evaluate(d["val"]["y"], pv, best_threshold(d["val"]["y"], pv))
        if vm["pr_auc"] > best[0]:
            best = (vm["pr_auc"], get_weights(model))
    train_time = time.time() - t0
    set_weights(model, best[1])
    thr = best_threshold(d["val"]["y"], predict(model, d["val"]["X"]))
    p_test = predict(model, d["test"]["X"])
    res = evaluate(d["test"]["y"], p_test, thr, d["test"]["df"])
    res.update(model="MLP (centralized)", strategy="centralized", train_time_s=round(train_time, 1), comm_MB_total=0.0)
    if verbose:
        print(f"  [Centralized MLP] PR-AUC {res['pr_auc']:.4f} | F1 {res['f1']:.4f}")
    return res, p_test


def run_federated_autoencoder(data=None, cfg=None, rounds=25, verbose=True):
    """Unsupervised Federated Autoencoder: trains ONLY on benign/unlabeled behavior across silos."""
    cfg = {**C.FL, **(cfg or {})}
    torch.manual_seed(C.SEED)
    d = data or prepare()
    Xtr, ytr, dtr = d["train"]["X"], d["train"]["y"], d["train"]["df"]
    parts = partition(dtr, cfg["partition"], cfg["num_clients"], cfg["dirichlet_alpha"])
    # Each Data Owner trains on its normal user-days (even 0-insider clients contribute 100%!)
    clients = [dict(X=Xtr[ix][ytr[ix] == 0], n=int((ytr[ix] == 0).sum())) for ix in parts]

    gmodel = BehavioralAutoencoder(Xtr.shape[1])
    gw = get_weights(gmodel)
    n_params = sum(w.size for w in gw)
    history = []
    t0 = time.time()
    for rnd in range(1, rounds + 1):
        results = []
        for k, c in enumerate(clients):
            local = BehavioralAutoencoder(Xtr.shape[1])
            set_weights(local, gw)
            train_local_autoencoder(local, c["X"], epochs=2, batch_size=cfg["batch_size"],
                                    lr=cfg["lr"], mu=0.05, seed=C.SEED + rnd + k)
            results.append((get_weights(local), c["n"], 1))
        gw = aggregate_fedavg(results)
        set_weights(gmodel, gw)
        pv, ref = anomaly_score_autoencoder(gmodel, d["val"]["X"])
        vm = evaluate(d["val"]["y"], pv, best_threshold(d["val"]["y"], pv))
        history.append(dict(round=rnd, val_pr_auc=vm["pr_auc"], val_f1=vm["f1"]))
    train_time = time.time() - t0

    pv, ref = anomaly_score_autoencoder(gmodel, d["val"]["X"])
    thr = best_threshold(d["val"]["y"], pv)
    p_test, _ = anomaly_score_autoencoder(gmodel, d["test"]["X"], scale_ref=ref)
    res = evaluate(d["test"]["y"], p_test, thr, d["test"]["df"])
    res.update(
        model="FL-Autoencoder (Unsupervised)",
        strategy="fed_autoencoder",
        partition=cfg["partition"],
        train_time_s=round(train_time, 1),
        comm_MB_total=round(2 * n_params * 4 * len(clients) * rounds / 1e6, 2),
    )
    if verbose:
        print(f"  [FL-Autoencoder] PR-AUC {res['pr_auc']:.4f} | ROC-AUC {res['roc_auc']:.4f} | F1 {res['f1']:.4f}")
    return res, p_test, history


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", choices=["fedavg", "fedprox", "fedyogi", "fedadam", "fednova"], default="fedprox")
    ap.add_argument("--partition", choices=["org", "iid", "dirichlet"], default=C.FL["partition"])
    ap.add_argument("--rounds", type=int, default=C.FL["rounds"])
    a = ap.parse_args()
    out = run(cfg=dict(strategy=a.strategy, partition=a.partition, rounds=a.rounds))[0]
    print(json.dumps(out, indent=2, default=str))
