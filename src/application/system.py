"""One five-site application. Dashboard and benchmarks share the same run path."""

import argparse
import json
import os
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from src.application.core import BAG, OUT, SEEDS, Company, train
from src.application.demo import MODES, Links
from src.application.recovery import reviewed_policy
import xgboost as xgb
from src.companies.experiment import OUT as SAVED, features, load
from src.companies.protocol import choose, metrics, spec
from src.security.identity import generate


def local_policy(nodes, parts, cut, adaptive, workflow, details=None):
    """Raw features, IDs and timestamps stay on the worker side of the simulation."""
    totals = []
    for node, (y, p) in zip(nodes, parts, strict=True):

        def observe(stamps, risk, levels, actions, p=p, y=y, node=node):
            if details is None:
                return
            # Report synthetic site-day aggregates only.
            frame = pd.DataFrame(
                {
                    "date": stamps.str.slice(0, 10),
                    "alert": (p >= cut).astype(int),
                    "risk": risk * 100,
                    "denied": (actions == 4).astype(int),
                    "held": (actions == 3).astype(int),
                }
            )
            daily = frame.groupby("date", as_index=False).agg(
                alerts=("alert", "sum"),
                risk=("risk", "max"),
                denied=("denied", "sum"),
                held=("held", "sum"),
            )
            details.append(
                {
                    "site": node.name,
                    "train": node.data.num_row(),
                    "days": len(y),
                    "alert": int((p >= cut).sum()),
                    "tp": int(((p >= cut) & (y > 0)).sum()),
                    "positive": int(y.sum()),
                    "daily": daily.round(2).to_dict("records"),
                }
            )

        r = reviewed_policy(
            [node],
            p,
            cut,
            adaptive,
            False,
            approve=workflow != "missing",
            sustained=workflow != "single",
            observe=observe,
        )
        totals.append(r)
    dig = sha256(
        "".join(r.pop("decisions_digest") for r in totals).encode()
    ).hexdigest()
    result = {k: sum(r[k] for r in totals) for k in totals[0]}
    result["access_us"] = result["policy_s"] * 1e6 / sum(len(y) for y, p in parts)
    return dict(**result, decisions_digest=dig)


def clients():
    nodes = []
    for f in load():
        node = Company()
        node.name = f.company.iloc[0]
        x = features(f)[1]
        y = f.label.to_numpy(int)
        fit = f.split.eq("train")
        node.data = xgb.DMatrix(x[fit], label=y[fit], nthread=1)
        node.windows = {
            k: (x[f.split.eq(k)], y[f.split.eq(k)]) for k in ("validation", "test")
        }
        test = f.loc[f.split.eq("test"), ["user", "date"]].reset_index(drop=True)
        # End-of-day decisions, no invented within-day ordering.
        node.events = test.assign(
            timestamp=test.date.dt.strftime("%Y-%m-%dT23:59:59Z")
        )[["user", "timestamp"]]
        nodes.append(node)
    return nodes


def reference(filename, seed):
    rows = pd.read_csv(SAVED / filename, converters={"cut": float})
    if "cohort" in rows:
        rows = rows[rows.cohort == "primary"]
    match = rows[
        (rows.seed == seed)
        & (rows.objective == "F1")
        & (rows.view == "context")
        & (rows.partition == "company")
    ]
    if len(match) != 1:
        raise ValueError("Missing or ambiguous reference")
    return match.iloc[0]


def execute(root, mode, seed, workflow="sustained", display=False):
    method = BAG
    start = perf_counter()
    nodes = clients()
    if display:
        print(method, mode, workflow, flush=True)
        for n in nodes:
            print(n.name, n.data.num_row(), "training days", flush=True)
    history = []

    def progress(idx, step, steps, counts, traffic):
        history.append(
            {
                "component": idx,
                "step": step,
                "steps": steps,
                "counts": counts,
                "payload": traffic,
            }
        )
        if display and step in {1, steps // 2, steps}:
            print(
                "Component",
                idx,
                "step",
                step,
                "of",
                steps,
                "local trees",
                counts,
                flush=True,
            )

    models = []
    with ThreadPoolExecutor(12) as pool:
        links = Links(root, nodes, mode, pool)
        stage = perf_counter()
        try:
            for idx in range(2):
                raw, _ = train(
                    nodes,
                    method,
                    idx,
                    seed,
                    links,
                    settings=spec(method, idx),
                    progress=progress,
                )
                links.distribute(raw)
                models.append(raw)
        finally:
            for link in links.sites:
                link.close()
        elapsed = perf_counter() - stage
        info = links.stats()
        # Offline evaluator receives scores and labels only, never feature records.
        cut = choose(*links.predict("validation"), 1)
        if cut != reference("validation_lock.csv", seed).cut:
            raise ValueError("Validation cutoff mismatch")
        parts = [site.predict("test") for site in links.sites]
    if any(site.delivered != models for site in links.sites):
        raise ValueError("Global model delivery mismatch")
    measured = metrics(*(np.concatenate(v) for v in zip(*parts, strict=True)), cut)
    ref = reference("runs.csv", seed)
    for key, value in measured.items():
        np.testing.assert_allclose(value, ref[key], rtol=0, atol=1e-10)
    if display:
        print("Test", {k: float(v) for k, v in measured.items()}, flush=True)
    sites = []
    policy = local_policy(nodes, parts, cut, MODES[mode][3], workflow, sites)
    total = perf_counter() - start
    for record, link in zip(sites, links.sites, strict=True):
        record.update(
            wire=link.wire,
            full=len(link.full),
            resumed=len(link.reused),
            received=len(link.delivered),
        )
    row = dict(
        mode=mode,
        seed=seed,
        method=method,
        workflow=workflow,
        fl_s=elapsed,
        total_s=total,
        verified=True,
        **info,
        overhead_bytes=info["wire_bytes"] - info["payload_bytes"],
        **policy,
    )
    if display:
        print(
            "Verified 5 clients, global models and predictions.",
            info["full"],
            "full,",
            info["resumed"],
            "resumed.",
            flush=True,
        )
    report = {"run": row, "sites": sites, "history": history, "cut": float(cut)}
    return report, lambda scenario: local_policy(
        nodes, parts, cut, MODES[mode][3], scenario
    )


def benchmark(root):
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    decisions = []
    for seed in SEEDS[:3]:
        modes = list(MODES)
        random.Random(seed).shuffle(modes)
        for mode in modes:
            report, replay = execute(root, mode, seed)
            row = report["run"]
            rows.append(row)
            print(seed, mode, row["total_s"], flush=True)
            if mode == "recovery":
                for scenario in ["missing", "single", "sustained"]:
                    res = replay(scenario)
                    if scenario == "sustained":
                        assert res["decisions_digest"] == row["decisions_digest"]
                    decisions.append(dict(seed=seed, workflow=scenario, **res))
    s = pd.DataFrame(rows)
    assert (
        s.groupby("seed")[["payload_bytes", "transcript", "decisions_digest"]]
        .nunique()
        .eq(1)
        .all()
        .all()
    )
    s.to_csv(OUT / "security.csv", index=False, mode="x")
    pd.DataFrame(decisions).to_csv(OUT / "recovery.csv", index=False, mode="x")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--simulate-review", action="store_true")
    parser.add_argument(
        "--dashboard", type=Path, default=Path("results/local_demo/dashboard.html")
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        generate(root, 5, ["S2", "S4", "H1"] if args.benchmark else ["H1"])
        if args.benchmark:
            return benchmark(root)
        data, _ = execute(
            root,
            "recovery",
            SEEDS[0],
            "sustained" if args.simulate_review else "missing",
            True,
        )
    out = args.dashboard
    out.parent.mkdir(exist_ok=True, parents=True)
    template = Path(__file__).with_name("dashboard.html").read_text()
    encoded = json.dumps(data, allow_nan=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    html = template.replace("/*RUN_DATA*/", encoded)
    with tempfile.NamedTemporaryFile(mode="w", dir=out.parent, delete=False) as file:
        file.write(html)
    os.replace(file.name, out)
    print(out.resolve().as_uri())


if __name__ == "__main__":
    main()
