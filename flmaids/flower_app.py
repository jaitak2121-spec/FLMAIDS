"""Official Flower (`flwr`) Server & Client execution integrated with AEE for Federated XGBoost.

Supports:
  1. `fedxgb_bagging` (with AEE AEAD channel encryption/decryption in Flower `Parameters`)
  2. `fedxgb_cyclic`  (with AEE AEAD channel encryption/decryption in Flower `Parameters`)
  3. Neural MLP strategies (`fedavg`, `fedprox`, `fedyogi`, `fedadam`) if requested

Run:
    .\.venv\Scripts\python.exe -m flmaids.flower_app --model xgb --strategy fedxgb_bagging --rounds 15
    .\.venv\Scripts\python.exe -m flmaids.flower_app --model xgb --strategy fedxgb_cyclic --rounds 14
"""
import argparse

import flwr as fl
from flwr.common import (
    Code,
    EvaluateIns,
    EvaluateRes,
    FitIns,
    FitRes,
    Parameters,
    Status,
    ndarrays_to_parameters,
    parameters_to_ndarrays,
)
from flwr.server.client_manager import SimpleClientManager
from flwr.server.client_proxy import ClientProxy
import numpy as np

from . import config as C
from .access_control import causal_risk_probs
from .aee import AdaptiveEncryptionEngine, evaluate_aee_integration
from .data import partition, prepare
from .metrics import best_balanced_threshold, best_threshold, evaluate
from .model import MLP, get_weights, predict, set_weights, train_local


class InProcessClientProxy(ClientProxy):
    """Lightweight Flower ClientProxy that executes real Flower Clients & Strategies on Windows without Ray."""

    def __init__(self, cid: str, client: fl.client.Client):
        super().__init__(cid)
        self.client = client

    def get_properties(self, ins, timeout, group_id):
        return self.client.get_properties(ins)

    def get_parameters(self, ins, timeout, group_id):
        return self.client.get_parameters(ins)

    def fit(self, ins: FitIns, timeout, group_id) -> FitRes:
        return self.client.fit(ins)

    def evaluate(self, ins: EvaluateIns, timeout, group_id) -> EvaluateRes:
        return self.client.evaluate(ins)

    def reconnect(self, ins, timeout, group_id):
        return None


class FlowerMLPClient(fl.client.NumPyClient):
    def __init__(self, X, y, in_dim):
        self.X, self.y = X, y
        self.model = MLP(in_dim, C.FL["hidden"], C.FL["dropout"])

    def get_parameters(self, config):
        return get_weights(self.model)

    def fit(self, parameters, config):
        set_weights(self.model, parameters)
        loss, _ = train_local(
            self.model, self.X, self.y,
            epochs=int(config.get("local_epochs", C.FL["local_epochs"])),
            batch_size=C.FL["batch_size"], lr=C.FL["lr"],
            mu=float(config.get("proximal_mu", 0.0)),
            loss_type=C.FL["loss_type"],
        )
        return get_weights(self.model), len(self.y), {"train_loss": float(loss)}

    def evaluate(self, parameters, config):
        set_weights(self.model, parameters)
        p = predict(self.model, self.X)
        return float(np.mean((p - self.y) ** 2)), len(self.y), {}


class FlowerXgbClient(fl.client.Client):
    """Official Flower XGBoost Client with optional AEE encryption of serialized tree bytes."""

    def __init__(self, cid, dtrain, dval, y_val, params, local_rounds=1, aee=None, silo_tier=1):
        self.cid = cid
        self.dtrain = dtrain
        self.dval = dval
        self.y_val = y_val
        self.params = params
        self.local_rounds = local_rounds
        self.num_train = dtrain.num_row()
        self.num_val = dval.num_row()
        self.aee = aee
        self.silo_tier = silo_tier

    def fit(self, ins: FitIns) -> FitRes:
        import xgboost as xgb

        global_round = int(ins.config.get("global_round", 1))
        if global_round == 1 or not ins.parameters.tensors:
            bst = xgb.train(self.params, self.dtrain, num_boost_round=self.local_rounds)
        else:
            prev = xgb.Booster(params=self.params)
            prev.load_model(bytearray(ins.parameters.tensors[0]))
            bst = xgb.train(self.params, self.dtrain, num_boost_round=self.local_rounds, xgb_model=prev)
            if ins.config.get("bagging_single_tree", False):
                total_trees = bst.num_boosted_rounds()
                bst = bst[total_trees - self.local_rounds: total_trees]

        raw = bytes(bst.save_raw("json"))
        metrics = {}
        if self.aee is not None:
            aad = f"flower|r={global_round}|cid={self.cid}".encode("utf-8")
            env, meta = self.aee.encrypt_payload(raw, self.silo_tier, f"silo_{self.cid}", aad)
            payload = env
            metrics["aee_tier"] = int(self.silo_tier)
            metrics["aee_enc_ms"] = float(meta["latency_ms"])
        else:
            payload = raw

        return FitRes(
            status=Status(code=Code.OK, message="OK"),
            parameters=Parameters(tensor_type="", tensors=[payload]),
            num_examples=self.num_train,
            metrics=metrics,
        )

    def evaluate(self, ins: EvaluateIns) -> EvaluateRes:
        import xgboost as xgb

        if not ins.parameters.tensors:
            return EvaluateRes(Status(Code.OK, "Empty"), 0.0, self.num_val, {})
        bst = xgb.Booster(params=self.params)
        bst.load_model(bytearray(ins.parameters.tensors[0]))
        pv = bst.predict(self.dval)
        m = evaluate(self.y_val, pv, best_threshold(self.y_val, pv))
        return EvaluateRes(
            status=Status(code=Code.OK, message="OK"),
            loss=float(1.0 - m["pr_auc"]),
            num_examples=self.num_val,
            metrics={"pr_auc": float(m["pr_auc"]), "f1": float(m["f1"])},
        )


def _decrypt_fit_results(aee, server_round, results):
    decrypted_results = []
    for proxy, fit_res in results:
        aad = f"flower|r={server_round}|cid={proxy.cid}".encode("utf-8")
        dec_tensors = []
        for env in fit_res.parameters.tensors:
            pt, _ = aee.decrypt_payload(env, f"silo_{proxy.cid}", aad)
            dec_tensors.append(pt)
        new_res = FitRes(
            status=fit_res.status,
            parameters=Parameters(tensor_type=fit_res.parameters.tensor_type, tensors=dec_tensors),
            num_examples=fit_res.num_examples,
            metrics=fit_res.metrics,
        )
        decrypted_results.append((proxy, new_res))
    return decrypted_results


class AEEFedXgbBagging(fl.server.strategy.FedXgbBagging):
    """Flower FedXgbBagging strategy wrapped with AEE AEAD verification & decryption."""

    def __init__(self, aee: AdaptiveEncryptionEngine | None = None, **kwargs):
        self.aee = aee
        super().__init__(**kwargs)

    def aggregate_fit(self, server_round, results, failures):
        if self.aee is not None and results:
            results = _decrypt_fit_results(self.aee, server_round, results)
        return super().aggregate_fit(server_round, results, failures)


class AEEFedXgbCyclic(fl.server.strategy.FedXgbCyclic):
    """Flower FedXgbCyclic strategy wrapped with AEE AEAD decryption & JSON-safe evaluation."""

    def __init__(self, aee: AdaptiveEncryptionEngine | None = None, evaluate_function=None, **kwargs):
        self.aee = aee
        self.evaluate_function = evaluate_function
        super().__init__(**kwargs)

    def aggregate_fit(self, server_round, results, failures):
        if self.aee is not None and results:
            results = _decrypt_fit_results(self.aee, server_round, results)
        return super().aggregate_fit(server_round, results, failures)

    def evaluate(self, server_round, parameters):
        if self.evaluate_function is None:
            return None
        return self.evaluate_function(server_round, parameters, {})


def run_flower(model_kind="xgb", strategy_name="fedxgb_bagging", rounds=15, part_scheme="org", use_aee=True):
    d = prepare()
    Xtr, ytr, dtr = d["train"]["X"], d["train"]["y"], d["train"]["df"]
    parts = partition(dtr, part_scheme)
    in_dim = Xtr.shape[1]
    cm = SimpleClientManager()
    aee = AdaptiveEncryptionEngine() if (model_kind == "xgb" and use_aee) else None

    if model_kind == "mlp":
        for cid, ix in enumerate(parts):
            cm.register(InProcessClientProxy(str(cid), FlowerMLPClient(Xtr[ix], ytr[ix], in_dim).to_client()))

        def eval_fn(rnd, ndarrays, cfg):
            m = MLP(in_dim, C.FL["hidden"], C.FL["dropout"])
            set_weights(m, ndarrays)
            pv = predict(m, d["val"]["X"])
            met = evaluate(d["val"]["y"], pv, best_threshold(d["val"]["y"], pv))
            if rnd % 5 == 0 or rnd == 1 or rnd == rounds:
                print(f"  [Flower {strategy_name}] round {rnd:2d} | val PR-AUC={met['pr_auc']:.4f} | val F1={met['f1']:.4f}")
            return float(1.0 - met["pr_auc"]), {"pr_auc": met["pr_auc"], "f1": met["f1"]}

        init_p = ndarrays_to_parameters(get_weights(MLP(in_dim, C.FL["hidden"], C.FL["dropout"])))
        kw = dict(fraction_fit=1.0, fraction_evaluate=0.0, min_fit_clients=len(parts),
                  min_available_clients=len(parts), evaluate_fn=eval_fn, initial_parameters=init_p,
                  on_fit_config_fn=lambda r: {"local_epochs": C.FL["local_epochs"],
                                              "proximal_mu": C.FL["proximal_mu"] if strategy_name == "fedprox" else 0.0})
        if strategy_name == "fedprox":
            strategy = fl.server.strategy.FedProx(proximal_mu=C.FL["proximal_mu"], **kw)
        elif strategy_name == "fedyogi":
            strategy = fl.server.strategy.FedYogi(eta=C.FL["server_lr"], tau=C.FL["server_tau"], **kw)
        elif strategy_name == "fedadam":
            strategy = fl.server.strategy.FedAdam(eta=C.FL["server_lr"], tau=C.FL["server_tau"], **kw)
        else:
            strategy = fl.server.strategy.FedAvg(**kw)
    else:
        import xgboost as xgb

        dval = xgb.DMatrix(d["val"]["X"], label=d["val"]["y"])
        dtest = xgb.DMatrix(d["test"]["X"], label=d["test"]["y"])
        M = len(parts)
        spw = float(np.sqrt((ytr == 0).sum() / max((ytr == 1).sum(), 1)))
        is_bag = strategy_name == "fedxgb_bagging"
        params = dict(
            objective="binary:logistic", base_score=0.5, eval_metric="aucpr", max_depth=C.FL_XGB["max_depth"],
            eta=C.FL_XGB["learning_rate"] / (M if is_bag else 2),
            subsample=0.8, colsample_bytree=0.8, scale_pos_weight=spw, tree_method="hist", seed=C.SEED,
        )
        for cid, ix in enumerate(parts):
            dm = xgb.DMatrix(Xtr[ix], label=ytr[ix])
            tier = aee.select_silo_update_tier(float(ytr[ix].mean())) if aee is not None else 1
            cm.register(
                InProcessClientProxy(
                    str(cid),
                    FlowerXgbClient(str(cid), dm, dval, d["val"]["y"], params, local_rounds=1, aee=aee, silo_tier=tier),
                )
            )

        def xgb_eval_fn(rnd, parameters: Parameters, cfg):
            if not parameters.tensors:
                return 0.0, {}
            bst = xgb.Booster(params=params)
            bst.load_model(bytearray(parameters.tensors[0]))
            pv = bst.predict(dval)
            met = evaluate(d["val"]["y"], pv, best_threshold(d["val"]["y"], pv))
            print(f"  [Flower {strategy_name}{'+AEE' if aee else ''}] round {rnd:2d} | "
                  f"val PR-AUC={met['pr_auc']:.4f} | val F1={met['f1']:.4f}")
            return float(1.0 - met["pr_auc"]), {"pr_auc": met["pr_auc"], "f1": met["f1"]}

        if is_bag:
            strategy = AEEFedXgbBagging(
                aee=aee,
                fraction_fit=1.0, fraction_evaluate=0.0, min_fit_clients=M, min_available_clients=M,
                evaluate_function=xgb_eval_fn,
                on_fit_config_fn=lambda r: {"global_round": r, "bagging_single_tree": True},
            )
        else:
            strategy = AEEFedXgbCyclic(
                aee=aee,
                fraction_fit=1.0, fraction_evaluate=0.0, min_fit_clients=M, min_available_clients=M,
                evaluate_function=xgb_eval_fn,
                on_fit_config_fn=lambda r: {"global_round": r, "bagging_single_tree": False},
            )

    server = fl.server.Server(client_manager=cm, strategy=strategy)
    hist = server.fit(num_rounds=rounds, timeout=None)

    if model_kind == "mlp":
        final_m = MLP(in_dim, C.FL["hidden"], C.FL["dropout"])
        set_weights(final_m, parameters_to_ndarrays(server.parameters))
        pv_raw = predict(final_m, d["val"]["X"])
        pt_raw = predict(final_m, d["test"]["X"])
    else:
        import xgboost as xgb
        bst = xgb.Booster(params=params)
        bst.load_model(bytearray(server.parameters.tensors[0]))
        pv_raw = bst.predict(dval)
        pt_raw = bst.predict(dtest)

    raw_thr = best_threshold(d["val"]["y"], pv_raw)
    sv = causal_risk_probs(d["val"]["df"], pv_raw, thr=raw_thr)
    st = causal_risk_probs(d["test"]["df"], pt_raw, thr=raw_thr)
    thr = best_threshold(d["val"]["y"], sv)
    bal_thr = best_balanced_threshold(d["val"]["y"], sv)
    res = evaluate(d["test"]["y"], st, thr, d["test"]["df"], bal_thr=bal_thr)
    print(f"\n[Flower Final Test - {strategy_name}{'+AEE' if aee else ''}] "
          f"BalAcc(Val)={100*res['balanced_accuracy']:.2f}% | BalAcc(ROC)={100*res['roc_balanced_accuracy']:.2f}% | "
          f"PR-AUC={res['pr_auc']:.4f} | ROC-AUC={res['roc_auc']:.4f} | F1={res['f1']:.4f} | "
          f"Insiders={res.get('insiders_detected')}")
    if aee is not None:
        _, ct, aee_sum = evaluate_aee_integration(d["test"]["df"], pt_raw, raw_thr, f"Flower {strategy_name} + AEE")
        print(f"[AEE Policy] Benign Tier1 Allow={aee_sum['benign_tier1_allow_pct']}% | "
              f"Malicious Hardened/Revoked (T3+T4)={aee_sum['malicious_hardened_or_revoked_pct']}% | "
              f"Latency Saved vs Static Heavy={aee_sum['latency_reduction_vs_static_heavy_pct']}%")
    return res, hist


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["xgb", "mlp"], default="xgb")
    ap.add_argument("--strategy", default="fedxgb_bagging",
                    choices=["fedxgb_bagging", "fedxgb_cyclic", "fedavg", "fedprox", "fedyogi", "fedadam"])
    ap.add_argument("--rounds", type=int, default=15)
    ap.add_argument("--partition", default="org", choices=["org", "iid", "dirichlet"])
    ap.add_argument("--no-aee", action="store_true")
    a = ap.parse_args()
    run_flower(a.model, a.strategy, a.rounds, a.partition, use_aee=not a.no_aee)
