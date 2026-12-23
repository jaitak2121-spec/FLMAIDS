"""Aggregate paired results, without using test scores for policy selection."""

import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t

from src.security.base import SUITES

D = Path("docs/security")
order = [*SUITES, "HA"]


def read(name):
    return pd.read_csv(D / (name + ".csv"))


def stats(frame, keys, group):
    rows = []
    for k, g in frame.groupby(keys, dropna=False):
        for col in g.select_dtypes("number"):
            if col in [*keys, "seed", "trial", "order"]:
                continue
            x = g[col].dropna()
            if not len(x):
                continue
            margin = t.ppf(0.975, len(x) - 1) * x.sem() if len(x) > 1 else np.nan
            rows.append(
                dict(
                    zip(keys, k),
                    experiment=group,
                    metric=col,
                    n=len(x),
                    mean=x.mean(),
                    median=x.median(),
                    sd=x.std(),
                    minimum=x.min(),
                    maximum=x.max(),
                    p95=x.quantile(0.95),
                    low=x.mean() - margin,
                    high=x.mean() + margin,
                )
            )
    return pd.DataFrame(rows)


def main():
    runs = pd.concat([read("training"), read("fresh"), read("scale")])
    assert len(runs) == 272 and runs.identical.all()
    assert not runs.duplicated(["seed", "profile", "clients", "connections"]).any()
    assert (
        (
            runs.groupby(["seed", "clients"])[
                ["accuracy", "f1", "threshold", "payload_bytes", "model_bytes"]
            ].nunique()
            == 1
        )
        .all()
        .all()
    )
    assert (
        runs[runs.clients == 5].groupby(["connections", "profile"]).size() == 10
    ).all()
    runs["protocol_bytes"] = runs.wire_bytes - runs.payload_bytes
    summary = [stats(runs, ["connections", "clients", "profile"], "transport")]
    pairs = []
    for (kind, n), d in runs.groupby(["connections", "clients"]):
        for base in ["S0", "S2"]:
            for field in ("seconds", "wire_bytes", "transfer_s"):
                wide = d.pivot(index="seed", columns="profile", values=field)
                for m in wide:
                    diff = wide[m] - wide[base]
                    for seed, val in diff.items():
                        pairs.append(
                            (
                                kind,
                                n,
                                base,
                                m,
                                field,
                                seed,
                                val,
                                val / wide.loc[seed, base] * 100,
                            )
                        )
    p = pd.DataFrame(
        pairs,
        columns=[
            "connections",
            "clients",
            "base",
            "profile",
            "outcome",
            "seed",
            "delta",
            "percent",
        ],
    )
    p.to_csv(D / "paired.csv", index=False)
    effects = stats(
        p, ["connections", "clients", "base", "profile", "outcome"], "paired"
    )
    effects["dz"] = effects["mean"] / effects.sd.replace(0, np.nan)
    effects.to_csv(D / "effects.csv", index=False)
    for name, keys in [
        ("alpha", ["alpha"]),
        ("policy", ["policy"]),
        ("micro", ["method", "payload_bytes"]),
        ("cascade", ["method"]),
    ]:
        summary.append(stats(read(name), keys, name))
    e = read("echo")
    summary.append(
        stats(
            e.drop_duplicates(["profile", "trial"])[
                ["profile", "handshake_us", "session_bytes", "overhead_bytes"]
            ],
            ["profile"],
            "handshake",
        )
    )
    summary.append(
        stats(
            e[["profile", "payload_bytes", "echo_us"]],
            ["profile", "payload_bytes"],
            "echo",
        )
    )
    pd.concat(summary).to_csv(D / "summary.csv", index=False)
    ref = read("training")
    full = read("policy").query('policy=="improved"')
    direct = read("delivery").set_index("seed").sort_index()
    assert len(direct) == 10 and direct.profile.eq("H1").all()
    for a, b in [("policy_tp", "tp"), ("policy_fp", "fp"), ("challenges", "step_up")]:
        np.testing.assert_array_equal(direct[a], full.set_index("seed").sort_index()[b])
    assert len(full) == 10 and len(read("policy")) == 40
    cols = [
        "seed",
        "accuracy",
        "balanced",
        "precision",
        "recall",
        "f1",
        "fpr",
        "tn",
        "fp",
        "fn",
        "tp",
    ]
    controls = ref[ref.profile.isin(["S0", "S2", "S4", "H1"])][
        ["profile", "seconds", "wire_bytes", *cols]
    ]
    integrated = (
        controls.query('profile=="H1"')[["seed", "seconds", "wire_bytes"]]
        .merge(full, on="seed", validate="1:1")
        .assign(profile="H1 + policy")
    )
    pd.concat([controls, integrated]).to_csv(D / "integrated.csv", index=False)
    rows = []
    for node in ET.parse("results/security/tests.xml").iter("testcase"):
        if "test_phase" in node.get("classname"):
            rows.append((node.get("name"), "pass" if len(node) == 0 else node[0].tag))
    assert rows
    pd.DataFrame(rows, columns=["test", "result"]).to_csv(D / "checks.csv", index=False)
    prop = []
    for m in order:
        tls = m != "S0"
        prop.append(
            [
                m,
                tls,
                tls,
                tls,
                tls,
                m in ["S4", "S5", "S6", "H1", "H2", "HA"],
                m in ["S4", "S5", "H1", "H2", "HA"],
                m in ["S6", "H1", "H2", "HA"],
            ]
        )
    props = pd.DataFrame(
        prop,
        columns=[
            "profile",
            "Encryption",
            "Integrity",
            "Peer auth",
            "Authenticated replay checks",
            "PQ exchange",
            "PQ signature",
            "Hybrid",
        ],
    )
    props.to_csv(D / "properties.csv", index=False)
    front = []
    for kind, d in runs[runs.clients == 5].groupby("connections"):
        table = d.groupby("profile")[["seconds", "wire_bytes"]].mean()
        for scope, candidates in [
            ("authenticated", order[1:]),
            ("PQ exchange", order[4:]),
            ("PQ both", ["S4", "S5", "H1", "H2", "HA"]),
            ("hybrid PQ both", ["H1", "H2", "HA"]),
        ]:
            for m in candidates:
                values = table.loc[candidates]
                dominated = (
                    (values <= table.loc[m]).all(axis=1)
                    & (values < table.loc[m]).any(axis=1)
                ).any()
                front.append((scope, kind, m, not dominated, *table.loc[m]))
    pd.DataFrame(
        front, columns=["scope", "connections", "profile", "pareto", "seconds", "bytes"]
    ).to_csv(D / "pareto.csv", index=False)


if __name__ == "__main__":
    main()
