"""Package allowlisted demonstration records and index public research artifacts."""

import re
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PUBLIC = Path("synthetic")
LOCAL = Path("results/synthetic_private")
OUT = Path("results/13_two_layer")
L1 = [
    "employee",
    "timestamp",
    "resource",
    "sensitivity",
    "permission",
    "authenticated",
    "mfa_success",
    "malicious",
    "authorized",
]
L2 = [
    "seed",
    "mode",
    "component",
    "round",
    "client",
    "payload",
    "upload_bytes",
    "download_bytes",
    "expired",
    "reconnect",
    "delay_ms",
    "status",
    "handshake_ms",
    "exchange_ms",
    "connection_bytes",
]


def export():
    q = pd.read_csv(LOCAL / "requests.csv")
    assert list(q) == L1 and len(q) == 84029
    assert q.employee.str.fullmatch(r"E[0-9]+").all()
    assert q.resource.isin(["portal", "case", "vault"]).all()
    assert q.authorized.eq(
        q.authenticated & (q.permission >= q.sensitivity) & ~q.malicious
    ).all()
    pd.testing.assert_frame_equal(q.head(60), pd.read_csv(PUBLIC / "l1_sample.csv"))
    logs = []
    for r in pd.read_csv(OUT / "l2.csv").itertuples():
        path = LOCAL / f"{r.seed}-{r.mode}.csv"
        e = pd.read_csv(path)
        assert list(e) == L2 and e.payload.str.fullmatch(r"\d+-\d+-\d+").all()
        assert e.seed.eq(r.seed).all() and e["mode"].eq(r.mode).all()
        assert len(e) == r.events == 900 and e.connection_bytes.sum() == r.wire_bytes
        np.testing.assert_allclose(
            [e.exchange_ms.mean(), e.exchange_ms.quantile(0.95)], [r.mean_ms, r.p95_ms]
        )
        if r.seed == 17 and r.mode == "C":
            pd.testing.assert_frame_equal(
                e.head(85), pd.read_csv(PUBLIC / "l2_sample.csv")
            )
        logs.append(path.read_text().splitlines()[1:])
    assert len(logs) == 50
    (PUBLIC / "l1_requests.csv").write_bytes((LOCAL / "requests.csv").read_bytes())
    (PUBLIC / "l2_exchanges.csv").write_text(
        ",".join(L2) + "\n" + "".join("\n".join(lines) + "\n" for lines in logs)
    )


def histogram():
    events = pd.read_csv(PUBLIC / "l2_exchanges.csv")
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), layout="constrained", sharex=True)
    bins = np.linspace(0, 10, 51)
    for ax, modes, title in zip(
        axes,
        [["A", "C"], ["B", "D-persistent", "D-resume"]],
        [
            "Reconnect every exchange",
            "Persistent connections and adaptive-policy repeats",
        ],
        strict=True,
    ):
        for key, color in zip(modes, ["#126782", "#cb532b", "#7572ac"], strict=False):
            v = events.loc[events["mode"] == key, "exchange_ms"].to_numpy()
            assert len(v) == 9000 and np.isfinite(v).all() and min(v) >= 0
            label = {
                "A": "A · Fresh",
                "B": "B · Persistent",
                "C": "C · PSK",
                "D-persistent": "D · Persistent",
                "D-resume": "D · PSK",
            }[key]
            ax.hist(
                v,
                bins,
                weights=np.full(len(v), 100 / len(v)),
                histtype="step",
                linewidth=1.8,
                color=color,
                label=f"{label}   ({(v > 10).sum()} above 10 ms)",
            )
        ax.set_title(title, loc="left", weight="bold")
        ax.set_ylabel("Exchanges per bin (%)")
        ax.legend(frameon=False, loc="upper right")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.2)
        ax.set_xlim(0, 10)
    axes[1].set_xlabel("Loopback exchange latency (ms)   ·   0.2 ms bins")
    fig.suptitle("L2 exchange latency   /   9,000 observations per arm", fontsize=15)
    fig.savefig(OUT / "latency_histograms.png", dpi=300)
    fig.savefig(OUT / "latency_histograms.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def index():
    files = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"], text=True
    ).splitlines()
    groups = {}
    for name in sorted(set(files)):
        p = Path(name)
        if p.suffix.lower() in {
            ".png",
            ".svg",
            ".pdf",
            ".jpg",
            ".jpeg",
            ".csv",
            ".tex",
            ".xlsx",
        }:
            groups.setdefault(str(p.parent), {}).setdefault(p.stem, []).append(p)
    lines = [
        "# Demonstration catalog",
        "",
        "[Bulk work and early alerts](21_bulk/README.md) · [Feature files](../synthetic/behavior_v2/README.md)",
        "",
        "[Matched investigation](20_investigation/README.md) · [New populations](../synthetic/replications/README.md) · [Study 20 ZIP](20_investigation/Overleaf.zip)",
        "",
        "[Verification and directory tree](19_verification/README.md) · [Overleaf ZIP](FLMAIDS-Overleaf.zip) · [Matched evaluation](18_release/README.md) · [Dashboard](18_release/dashboard.html) · [Previous review](17_review/README.md) · [Earlier audit](16_audit/README.md) · [Original application](15_application/README.md) · [Research report](../docs/paper/REPORT.md) · [900-tree print edition](../docs/blend/FLMAIDS_primary_results.pdf) · [Datasets and schemas](../synthetic/README.md)",
        "",
        "Start with the application tables and the separate CERT benchmark. The catalog below also includes earlier studies and contributor files for reference. Each folder keeps its own evaluation protocol.",
        "",
        "## Archived L2 latency histograms",
        "",
        "Each arm includes ten runs of 900 exchanges. The plot combines both read holds and counts observations above the display range in each legend. Percentages include all observations in the denominator. These are exchange times, including connection setup when needed. L1 only retained aggregate timing statistics.",
        "",
        "![L2 latency distributions](13_two_layer/latency_histograms.png)",
        "",
        "[Vector figure](13_two_layer/latency_histograms.pdf) · [Exchange log](../synthetic/l2_exchanges.csv)",
        "",
        "## Study guides",
        "",
    ]
    for name in sorted(files):
        if re.fullmatch(r"results/[^/]+/README.md", name):
            p = Path(name)
            lines.append(f"- [{p.parent.name}]({p.relative_to('results')})")
    for folder, entries in sorted(
        groups.items(),
        key=lambda item: (
            item[0] != "results/21_bulk",
            item[0] != "results/20_investigation",
            item[0] != "results/18_release",
            item[0] not in ["results/17_review", "results/16_audit", "results/15_application", "docs/blend", "synthetic/departments"],
            item[0],
        ),
    ):
        lines.extend(["", f"## {folder}", "", "| Artifact | Files |", "|---|---|"])
        for stem, paths in entries.items():
            links = " · ".join(f"[{p.suffix[1:].upper()}](../{p})" for p in paths)
            lines.append(f"| `{stem}` | {links} |")
    Path("results/DEMO.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    import sys

    if "--export" in sys.argv:
        export()
    histogram()
    index()
