"""Offline aggregate audit. Labels and scenarios are consulted only after scoring."""

import json
from hashlib import sha256

import numpy as np
import pandas as pd
from sklearn.metrics import auc, precision_recall_curve

from src.application.audit import BASE
from src.application.core import (
    BAG,
    CYC,
    GRID,
    OUT,
    SEEDS,
    clients,
    threshold,
    train,
    tree,
)
from src.application.study import ensemble
from src.departments.generate import DATA, PROFILES, TEST, simulate, split
from src.security.policy import trace


def profiles():
    rows = []
    frames = []
    for site in PROFILES:
        f = simulate(site)
        assert (
            sha256(f.to_csv(index=False).encode()).digest()
            == sha256((DATA / f"{site}.csv").read_bytes()).digest()
        )
        assert not f.isna().any().any() and not f.duplicated(["user", "date"]).any()
        for a, b, c in [
            ("Logon", "Logoff", "logon"),
            ("Connect", "Disconnect", "device"),
        ]:
            assert f[a].eq(f[b]).all() and (2 * f[a]).eq(f[c]).all()
        f["prior_positive"] = f.groupby("user").label.shift().eq(1)
        for part, g in f.groupby(split(f.date)):
            rows.append(
                {
                    "site": site,
                    "split": part,
                    "people": g.user.nunique(),
                    "days": len(g),
                    "positive": g.label.sum(),
                    "prevalence": g.label.mean(),
                    "copy": g.scenario.eq(1).sum(),
                    "send": g.scenario.eq(2).sum(),
                    "admin": g.scenario.eq(3).sum(),
                    "continued": (g.prior_positive & g.label.eq(1)).sum(),
                    "mean_file": g.file.mean(),
                    "mean_http": g.http.mean(),
                    "mean_email": g.email.mean(),
                    "late_share": g.filter(regex="_offhours$").to_numpy().sum()
                    / g[["file", "http", "email", "logon", "device"]].to_numpy().sum(),
                }
            )
        frames.append(f[f.date >= TEST])
    pd.DataFrame(rows).to_csv(OUT / "profiles.csv", index=False)
    return pd.concat(frames, ignore_index=True)


def holds(f, risk):
    direct = risk >= 0.7
    tier = np.searchsorted([0.2, 0.45, 0.7], risk, side="right") + 1
    denied = pd.Series(direct).groupby(f.user).cummax()
    first = denied & ~denied.groupby(f.user).shift(fill_value=False)
    clean = f.label.eq(0)
    carry = denied & ~direct
    originated = f.user.isin(f.user[first & clean])
    outcomes = np.where(denied, 4, tier)
    row = {
        "accounts": first.sum(),
        "first_benign": (first & clean).sum(),
        "direct": direct.sum(),
        "denied": denied.sum(),
        "benign_direct": (direct & clean).sum(),
        "benign_carried": (carry & clean).sum(),
        "benign_denied": (denied & clean).sum(),
        "carried_after_benign": (carry & clean & originated).sum(),
        "malicious_denied": (denied & ~clean).sum(),
        "max_benign_days": (denied & clean).groupby(f.user).sum().max(),
        "decisions_digest": sha256(bytes(outcomes.tolist())).hexdigest(),
    }
    return row


def convergence(nodes, models, method, ids, seed):
    x = np.vstack([n.windows["validation"][0] for n in nodes])
    y = np.concatenate([n.windows["validation"][1] for n in nodes])
    done = []
    step = 0
    for idx, raw in zip(ids, models, strict=True):
        model = tree(raw)
        stride = GRID[idx][-1] * (5 if method == BAG else 1)
        for k in range(stride, 121, stride):
            step += 1
            if k != 120 and step != 1 and step % (2 if method == BAG else 10):
                continue
            p = model.inplace_predict(x, iteration_range=(0, k))
            pr, re, _ = precision_recall_curve(y, np.mean(done + [p], axis=0))
            yield {
                "method": method,
                "seed": seed,
                "step": step,
                "component": idx,
                "trees": 120 * len(done) + k,
                "validation_pr_auc": auc(re, pr),
            }
        done.append(p)


def run():
    if OUT.resolve() == BASE.resolve():
        raise ValueError("Use a separate output")
    f = profiles()
    locks = []
    breakdown = []
    curves = []
    for folder, version in [(BASE, "original"), (OUT, "history")]:
        lock = json.loads((folder / "lock.json").read_text())
        ref = pd.read_csv(folder / "detection.csv").set_index(["method", "seed"])
        for method in [BAG] if version == "original" else [BAG, CYC]:
            ids = lock[method]
            nodes = clients(
                lock.get("prefix", {}).get(method, "") + GRID[ids[0]][0], True
            )
            assert pd.concat([n.events.user for n in nodes], ignore_index=True).equals(
                f.user
            )
            for seed in SEEDS:
                models = [train(nodes, method, i, seed)[0] for i in ids]
                r = ref.loc[method, seed]
                assert sha256(b"".join(models)).hexdigest() == r.model_digest
                cut = threshold(*ensemble(nodes, models, "validation"))
                y, p = ensemble(nodes, models, "test")
                assert (
                    np.array_equal(y, f.label)
                    and sha256(p.tobytes()).hexdigest() == r.prediction_digest
                    and np.isclose(cut, r.cut)
                )
                pred = p >= cut
                if version == "history":
                    curves.extend(convergence(nodes, models, method, ids, seed))
                if method == BAG:
                    locks.append(
                        dict(
                            version=version,
                            seed=seed,
                            **holds(f, trace(f.user, p, cut, 0.25)),
                        )
                    )
                for key, col in [
                    ("department", f.department),
                    ("scenario", f.scenario),
                    ("previous_positive", f.prior_positive),
                ]:
                    for name, ix in f.groupby(col).groups.items():
                        pos = y[ix].astype(bool)
                        breakdown.append(
                            {
                                "version": version,
                                "method": method,
                                "seed": seed,
                                "group": key,
                                "value": name,
                                "days": len(ix),
                                "positive": pos.sum(),
                                "tp": (pred[ix] & pos).sum(),
                                "fp": (pred[ix] & ~pos).sum(),
                            }
                        )
                print(version, method, seed, flush=True)
    pd.DataFrame(locks).to_csv(OUT / "holds.csv", index=False)
    pd.DataFrame(breakdown).to_csv(OUT / "errors.csv", index=False)
    pd.DataFrame(curves).to_csv(OUT / "convergence.csv", index=False)


if __name__ == "__main__":
    run()
