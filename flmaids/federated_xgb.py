"""Federated XGBoost strategies for CERT r4.2 with Adaptive Encryption Engine (AEE) integration.

Implements:
  1. FedXgbBagging + AEE (`flwr.server.strategy.fedxgb_bagging.aggregate`):
     Each Data Owner boosts 1 new tree per round on top of the global Booster (`base_score=0.5`),
     slices the new tree JSON bytes, and encrypts the update via `AdaptiveEncryptionEngine`
     (tier selected adaptively from the silo's threat/positive rate) before sending it to the
     FL Coordinator. The Coordinator authenticates & decrypts each envelope losslessly and
     aggregates all M trees into the global ensemble.

  2. FedXgbCyclic + AEE (`flwr.server.strategy.FedXgbCyclic` protocol):
     One Data Owner boosts per step and sends its AEE-encrypted Booster JSON sequentially around
     the ring (`cyclic_cycles` full cycles across all M Data Owners).
"""
import argparse
import json
import time

from flwr.server.strategy.fedxgb_bagging import aggregate as flower_bagging_aggregate
import numpy as np

from . import config as C
from .access_control import causal_risk_probs
from .aee import AdaptiveEncryptionEngine, TIER_SPECS
from .data import partition, prepare
from .metrics import best_balanced_threshold, best_threshold, evaluate


def _load_booster(xgb, raw_bytes, params):
    bst = xgb.Booster(params=params)
    bst.load_model(bytearray(raw_bytes))
    return bst


def run_bagging(data=None, cfg=None, part_scheme=None, use_aee=True, save=True, verbose=True):
    """Run Federated XGBoost (FedXgbBagging) integrated with AEE channel encryption."""
    import xgboost as xgb

    cfg = {**C.FL_XGB, **(cfg or {})}
    part_scheme = part_scheme or C.FL["partition"]
    d = data or prepare()
    Xtr, ytr, dtr = d["train"]["X"], d["train"]["y"], d["train"]["df"]
    parts = partition(dtr, part_scheme, C.FL["num_clients"], C.FL["dirichlet_alpha"])

    dval = xgb.DMatrix(d["val"]["X"], label=d["val"]["y"])
    dtest = xgb.DMatrix(d["test"]["X"], label=d["test"]["y"])
    client_dmats = [xgb.DMatrix(Xtr[ix], label=ytr[ix]) for ix in parts]
    M = len(client_dmats)

    aee = AdaptiveEncryptionEngine() if use_aee else None
    silo_tiers = {}
    if aee is not None:
        for k, ix in enumerate(parts):
            silo_tiers[k] = aee.select_silo_update_tier(float(ytr[ix].mean()))

    global_spw = float(np.sqrt((ytr == 0).sum() / max((ytr == 1).sum(), 1)))
    params = dict(
        objective="binary:logistic",
        base_score=0.5,  # Critical in XGBoost >=2.0 FL so 0-positive clients share identical margin origin!
        eval_metric="aucpr",
        max_depth=cfg["max_depth"],
        eta=cfg["learning_rate"] / max(M, 1),
        subsample=cfg["subsample"],
        colsample_bytree=cfg["colsample_bytree"],
        reg_lambda=cfg["reg_lambda"],
        scale_pos_weight=global_spw,
        tree_method="hist",
        seed=C.SEED,
    )

    rounds = cfg["rounds"]
    if verbose:
        tier_str = (
            ", ".join(f"S{k}:T{silo_tiers[k]}" for k in range(M))
            if aee else "plaintext"
        )
        print(f"[FL-XGB:Bagging{'+AEE' if use_aee else ''}] {M} Data Owners | rounds={rounds} | "
              f"AEE channel tiers=[{tier_str}]")

    global_bytes = None
    comm_bytes = 0
    aee_crypto_ms = 0.0
    aee_overhead_bytes = 0
    history, best = [], (-1.0, None, 0)
    t0 = time.time()

    for rnd in range(1, rounds + 1):
        round_trees = []
        for k, dm in enumerate(client_dmats):
            p_k = {**params, "seed": C.SEED + rnd * 17 + k}
            if global_bytes is None:
                bst_k = xgb.train(p_k, dm, num_boost_round=1)
                new_tree_bst = bst_k
            else:
                comm_bytes += len(global_bytes)
                prev_bst = _load_booster(xgb, global_bytes, p_k)
                bst_k = xgb.train(p_k, dm, num_boost_round=1, xgb_model=prev_bst)
                n_boosted = bst_k.num_boosted_rounds()
                new_tree_bst = bst_k[n_boosted - 1: n_boosted]

            tree_bytes = bytes(new_tree_bst.save_raw("json"))
            if aee is not None:
                entity = f"silo_{k}"
                aad = f"bagging|r={rnd}|k={k}".encode("utf-8")
                env, meta = aee.encrypt_payload(tree_bytes, silo_tiers[k], entity, aad)
                dec_bytes, dec_ms = aee.decrypt_payload(env, entity, aad)
                assert dec_bytes == tree_bytes, "AEE tree decryption mismatch!"
                aee_crypto_ms += meta["latency_ms"] + dec_ms
                aee_overhead_bytes += meta["overhead_bytes"]
                comm_bytes += len(env)
                round_trees.append(dec_bytes)
            else:
                comm_bytes += len(tree_bytes)
                round_trees.append(tree_bytes)

        for tb in round_trees:
            global_bytes = flower_bagging_aggregate(global_bytes, tb)

        g_bst = _load_booster(xgb, global_bytes, params)
        pv_raw = g_bst.predict(dval)
        raw_t = best_threshold(d["val"]["y"], pv_raw)
        vm_raw = evaluate(d["val"]["y"], pv_raw, raw_t)
        sv = causal_risk_probs(d["val"]["df"], pv_raw, thr=raw_t)
        vm = evaluate(d["val"]["y"], sv, best_threshold(d["val"]["y"], sv),
                      bal_thr=best_balanced_threshold(d["val"]["y"], sv))
        history.append(dict(round=rnd, val_pr_auc=vm_raw["pr_auc"], val_ewma_pr_auc=vm["pr_auc"],
                            val_roc_auc=vm["roc_auc"], val_f1=vm["f1"], val_bal_acc=vm["balanced_accuracy"]))
        if vm_raw["pr_auc"] >= best[0]:
            best = (vm_raw["pr_auc"], global_bytes, rnd)
        if verbose and (rnd % 5 == 0 or rnd == 1 or rnd == rounds):
            print(f"  round {rnd:2d}/{rounds} | trees={g_bst.num_boosted_rounds():3d} | "
                  f"val PR-AUC {vm['pr_auc']:.4f} | val BalAcc {100*vm['balanced_accuracy']:.2f}%")

    train_time = time.time() - t0
    best_bst = _load_booster(xgb, best[1], params)
    p_val_raw = best_bst.predict(dval)
    p_test_raw = best_bst.predict(dtest)
    raw_thr = best_threshold(d["val"]["y"], p_val_raw)
    s_val = causal_risk_probs(d["val"]["df"], p_val_raw, thr=raw_thr)
    s_test = causal_risk_probs(d["test"]["df"], p_test_raw, thr=raw_thr)
    thr = best_threshold(d["val"]["y"], s_val)
    bal_thr = best_balanced_threshold(d["val"]["y"], s_val)
    res = evaluate(d["test"]["y"], s_test, thr, d["test"]["df"], bal_thr=bal_thr)
    res.update(
        model="FL-XGBoost (FedXgbBagging + AEE)" if use_aee else "FL-XGBoost (FedXgbBagging)",
        strategy="fedxgb_bagging",
        partition=part_scheme,
        raw_threshold=raw_thr,
        best_round=best[2],
        train_time_s=round(train_time, 1),
        comm_MB_total=round(comm_bytes / 1e6, 2),
        aee_fl_crypto_ms=round(aee_crypto_ms, 2),
        aee_fl_overhead_KB=round(aee_overhead_bytes / 1024.0, 2),
        aee_silo_tiers={f"silo_{k}": TIER_SPECS[t]["name"] for k, t in silo_tiers.items()},
        aee_lossless_verified=bool(use_aee),
    )
    if save:
        C.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        np.save(C.RESULTS_DIR / f"fl_xgb_bagging_{part_scheme}_test_scores.npy", s_test)
        np.save(C.RESULTS_DIR / f"fl_xgb_bagging_{part_scheme}_raw_scores.npy", p_test_raw)
        (C.RESULTS_DIR / f"fl_xgb_bagging_{part_scheme}_metrics.json").write_text(json.dumps(res, indent=2, default=str))
    return res, s_test, history, p_test_raw


def run_cyclic(data=None, cfg=None, part_scheme=None, use_aee=True, save=True, verbose=True):
    """Run Federated XGBoost (FedXgbCyclic) integrated with AEE channel encryption."""
    import xgboost as xgb

    cfg = {**C.FL_XGB, **(cfg or {})}
    part_scheme = part_scheme or C.FL["partition"]
    d = data or prepare()
    Xtr, ytr, dtr = d["train"]["X"], d["train"]["y"], d["train"]["df"]
    parts = partition(dtr, part_scheme, C.FL["num_clients"], C.FL["dirichlet_alpha"])

    dval = xgb.DMatrix(d["val"]["X"], label=d["val"]["y"])
    dtest = xgb.DMatrix(d["test"]["X"], label=d["test"]["y"])
    client_dmats = [xgb.DMatrix(Xtr[ix], label=ytr[ix]) for ix in parts]
    M = len(client_dmats)

    aee = AdaptiveEncryptionEngine() if use_aee else None
    silo_tiers = {}
    if aee is not None:
        for k, ix in enumerate(parts):
            silo_tiers[k] = aee.select_silo_update_tier(float(ytr[ix].mean()))

    global_spw = float(np.sqrt((ytr == 0).sum() / max((ytr == 1).sum(), 1)))
    params = dict(
        objective="binary:logistic",
        base_score=0.5,
        eval_metric="aucpr",
        max_depth=cfg["max_depth"],
        eta=cfg["learning_rate"] * 0.5,
        subsample=cfg["subsample"],
        colsample_bytree=cfg["colsample_bytree"],
        reg_lambda=cfg["reg_lambda"],
        scale_pos_weight=global_spw,
        tree_method="hist",
        seed=C.SEED,
    )

    total_cycles = max(cfg.get("cyclic_cycles", 8), cfg["rounds"] // max(M, 1))
    total_steps = total_cycles * M
    if verbose:
        tier_str = (
            ", ".join(f"S{k}:T{silo_tiers[k]}" for k in range(M))
            if aee else "plaintext"
        )
        print(f"[FL-XGB:Cyclic{'+AEE' if use_aee else ''}] {M} Data Owners | {total_cycles} cycles "
              f"({total_steps} sequential steps) | AEE channel tiers=[{tier_str}]")

    global_bytes = None
    comm_bytes = 0
    aee_crypto_ms = 0.0
    aee_overhead_bytes = 0
    history, best = [], (-1.0, None, 0)
    t0 = time.time()

    for step in range(1, total_steps + 1):
        k = (step - 1) % M
        prev_bst = _load_booster(xgb, global_bytes, params) if global_bytes else None
        if global_bytes:
            comm_bytes += len(global_bytes)
        bst = xgb.train({**params, "seed": C.SEED + step}, client_dmats[k],
                        num_boost_round=1, xgb_model=prev_bst)
        raw_bytes = bytes(bst.save_raw("json"))

        if aee is not None:
            entity = f"silo_{k}"
            aad = f"cyclic|step={step}|k={k}".encode("utf-8")
            env, meta = aee.encrypt_payload(raw_bytes, silo_tiers[k], entity, aad)
            dec_bytes, dec_ms = aee.decrypt_payload(env, entity, aad)
            assert dec_bytes == raw_bytes, "AEE cyclic booster decryption mismatch!"
            aee_crypto_ms += meta["latency_ms"] + dec_ms
            aee_overhead_bytes += meta["overhead_bytes"]
            comm_bytes += len(env)
            global_bytes = dec_bytes
        else:
            comm_bytes += len(raw_bytes)
            global_bytes = raw_bytes

        pv_raw = bst.predict(dval)
        raw_t = best_threshold(d["val"]["y"], pv_raw)
        vm_raw = evaluate(d["val"]["y"], pv_raw, raw_t)
        sv = causal_risk_probs(d["val"]["df"], pv_raw, thr=raw_t)
        vm = evaluate(d["val"]["y"], sv, best_threshold(d["val"]["y"], sv),
                      bal_thr=best_balanced_threshold(d["val"]["y"], sv))
        history.append(dict(round=step, val_pr_auc=vm_raw["pr_auc"], val_ewma_pr_auc=vm["pr_auc"],
                            val_roc_auc=vm["roc_auc"], val_f1=vm["f1"], val_bal_acc=vm["balanced_accuracy"]))
        if step % M == 0 and vm_raw["pr_auc"] >= best[0]:
            best = (vm_raw["pr_auc"], global_bytes, step)
        if verbose and (step % M == 0 or step == 1):
            print(f"  step {step:2d}/{total_steps} (cycle {step // M}/{total_cycles}) | "
                  f"val PR-AUC {vm['pr_auc']:.4f} | val BalAcc {100*vm['balanced_accuracy']:.2f}%")

    train_time = time.time() - t0
    best_bst = _load_booster(xgb, best[1] or global_bytes, params)
    p_val_raw = best_bst.predict(dval)
    p_test_raw = best_bst.predict(dtest)
    raw_thr = best_threshold(d["val"]["y"], p_val_raw)
    s_val = causal_risk_probs(d["val"]["df"], p_val_raw, thr=raw_thr)
    s_test = causal_risk_probs(d["test"]["df"], p_test_raw, thr=raw_thr)
    thr = best_threshold(d["val"]["y"], s_val)
    bal_thr = best_balanced_threshold(d["val"]["y"], s_val)
    res = evaluate(d["test"]["y"], s_test, thr, d["test"]["df"], bal_thr=bal_thr)
    res.update(
        model="FL-XGBoost (FedXgbCyclic + AEE)" if use_aee else "FL-XGBoost (FedXgbCyclic)",
        strategy="fedxgb_cyclic",
        partition=part_scheme,
        raw_threshold=raw_thr,
        best_round=best[2],
        train_time_s=round(train_time, 1),
        comm_MB_total=round(comm_bytes / 1e6, 2),
        aee_fl_crypto_ms=round(aee_crypto_ms, 2),
        aee_fl_overhead_KB=round(aee_overhead_bytes / 1024.0, 2),
        aee_silo_tiers={f"silo_{k}": TIER_SPECS[t]["name"] for k, t in silo_tiers.items()},
        aee_lossless_verified=bool(use_aee),
    )
    if save:
        C.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        np.save(C.RESULTS_DIR / f"fl_xgb_cyclic_{part_scheme}_test_scores.npy", s_test)
        np.save(C.RESULTS_DIR / f"fl_xgb_cyclic_{part_scheme}_raw_scores.npy", p_test_raw)
        (C.RESULTS_DIR / f"fl_xgb_cyclic_{part_scheme}_metrics.json").write_text(json.dumps(res, indent=2, default=str))
    return res, s_test, history, p_test_raw


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["bagging", "cyclic", "both"], default="both")
    ap.add_argument("--partition", choices=["org", "iid", "dirichlet"], default=C.FL["partition"])
    ap.add_argument("--no-aee", action="store_true")
    a = ap.parse_args()
    use_aee = not a.no_aee
    if a.mode in ("bagging", "both"):
        print(json.dumps(run_bagging(part_scheme=a.partition, use_aee=use_aee)[0], indent=2, default=str))
    if a.mode in ("cyclic", "both"):
        print(json.dumps(run_cyclic(part_scheme=a.partition, use_aee=use_aee)[0], indent=2, default=str))
