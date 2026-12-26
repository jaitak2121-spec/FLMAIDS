"""Regenerate paper tables and graphics using only reviewed aggregates."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from scripts.comparison_order import render, verified

OUT = Path("results/13_two_layer")


def report():
    _, _, fits, _, tls, _ = verified()
    d, a, t = [pd.read_csv(OUT / f"{name}.csv") for name in ("inference", "l1", "l2")]
    assert (len(d), len(a), len(t)) == (20, 40, 50)
    alt = pd.read_csv("docs/blend/balanced_audit.csv").query(
        "method=='Blend' and rule!='Locked F2'"
    )
    assert len(alt) == 10 and round(alt.balanced.mean() * 100, 2) == 99.1
    stats = []
    for label, data, keys in [
        ("CERT", d, ["trees"]),
        ("training", tls, ["arm"]),
        ("L1", a, ["rule", "keys"]),
        ("L2", t, ["mode"]),
    ]:
        for key, g in data.groupby(keys):
            assert len(g) == g.seed.nunique() == 10
            for field in g.select_dtypes("number").columns.difference(["seed", *keys]):
                if g[field].notna().all():
                    stats.append(
                        [
                            label,
                            " / ".join(map(str, key)),
                            field,
                            len(g),
                            g[field].mean(),
                            g[field].std(),
                        ]
                    )
    pd.DataFrame(
        stats, columns=["study", "configuration", "metric", "runs", "mean", "sample_sd"]
    ).to_csv(OUT / "summary.csv", index=False)
    text = render().split("## 1.")[1].split("**Primary detector.**")[0]
    page = (
        """# FLMAIDS · Detection and two-layer security

[Tables with sample SDs](summary.csv) · [Synthetic schemas and reproduction](../../synthetic/README.md) · [Vector figure](workflows.pdf)

Sections 1–3 use CERT r4.2. Sections 4–7 distinguish the original secured training measurements from supplemental workload replays. Each new mean uses ten runs on one workload. The same 2011 cohort has been examined previously.

## 1."""
        + text
        + """[120-tree seed records](../../docs/paper/models.csv)

## 3. Accuracy and efficiency models

| FedXgbBagging | Balanced accuracy ± SD | Precision | Recall | F1 | PR-AUC | Batch ms | UBJ kB |
|---|---:|---:|---:|---:|---:|---:|---:|
"""
    )
    for n in [900, 90]:
        g = d[d.trees == n]
        r = g.mean()
        page += f"| {n} trees | {r.balanced:.2%} ± {g.balanced.std() * 100:.2f} pp | {r.precision:.2%} | {r.recall:.2%} | {r.f1:.2%} | {r.pr_auc:.4f} | {r.median_ms:.2f} | {r.ubj_bytes / 1000:.1f} |\n"
    small = fits[fits.name == "Selected"].mean(numeric_only=True)
    page += f"""
[Checkpoint replay](inference.csv) uses the median of five warm single-thread predictions per run on 84,029 active days, including ensemble averaging. Feature preparation and EWMA are excluded. Seeds and features differ between model families. The 90-tree efficiency reference took {small.seconds:.3f} s to fit and aggregate with {small.rss_mb:.1f} MB RSS in its original study. The secured 900-tree timings below include delivery, so the two fit times have different scopes.

The primary result uses the original validation F2 thresholds. The [99.10% alternative](../../docs/blend/BALANCED.md) is retrospective and excluded from both model rows and synthetic decisions. Training ended in October 2010. Validation covered November–December. There were 244 malicious test days.

## 4. Full hybrid TLS versus verified PSK

A and C reconnect on every exchange of the same serialized updates. The table uses synthetic L2 schedules with real TLS. Exchange includes the scheduled read hold. Full and resumed columns measure handshakes only.

| Mode | Full per run | Resumed per run | Full ms | Resumed ms | Exchange ms | Traffic MB |
|---|---:|---:|---:|---:|---:|---:|
"""
    m = t.groupby("mode").mean(numeric_only=True)
    for k, label in [("A", "A · fresh, no tickets"), ("C", "C · verified PSK")]:
        r = m.loc[k]
        resumed = f"{r.resumed_ms:.3f}" if r.resumed else "—"
        page += f"| {label} | {r.full:.0f} | {r.resumed:.0f} | {r.full_ms:.3f} | {resumed} | {r.mean_ms:.3f} | {r.wire_bytes / 1e6:.2f} |\n"
    page += f"""
C saved {(m.loc["A", "wire_bytes"] - m.loc["C", "wire_bytes"]) / 1e6:.2f} MB per replay. Every component start and simulated expiry required fresh authentication. No model bytes were sent as early data.

## 5. Static versus risk-adaptive hybrid security

Original [900-tree training runs](../../docs/blend/transport.csv), without the synthetic expiry schedule. Compare only within each connection mode. The employee policy runs outside the FL timer. D uses the existing adaptive employee keys and the same department transport as its static counterpart.

| Mode | Employee keys | Fit + delivery s ± SD | Peak RSS MB | TLS MB |
|---|---|---:|---:|---:|
"""
    for k, label, policy in [
        ("A2", "Persistent", "Fixed"),
        ("B1", "Persistent", "Adaptive"),
        ("A3", "Reconnect PSK", "Fixed"),
        ("B2", "Reconnect PSK", "Adaptive"),
    ]:
        g = tls[tls.arm == k]
        page += f"| {label} | {policy} | {g.seconds.mean():.2f} ± {g.seconds.std():.2f} | {g.rss_mb.mean():.1f} | {g.wire_bytes.mean() / 1e6:.2f} |\n"
    page += """
[Paired intervals](../../docs/blend/summary.csv) include zero for both timing differences. All 40 fits preserved predictions. The security policy confers no demonstrated detection improvement.

## 6. Synthetic L1 employee requests

[Request results](l1.csv) per 84,029 synthetic requests, including 68,594 authorized and 1,726 independently simulated misuse attempts. False denials include failed challenges on authorized requests. Unnecessary challenges count prompts on authorized requests. Mean and p95 are averages of per-run latency statistics in microseconds.

| Rule | Keys | False denials | Misuse blocked | Unauthorized grants | Unnecessary challenges | Mean µs | p95 µs |
|---|---|---:|---:|---:|---:|---:|---:|
"""
    for (rule, key), r in (
        a.groupby(["rule", "keys"]).mean(numeric_only=True).iterrows()
    ):
        page += f"| {rule} | {key} | {r.false_denials:.1f} | {r.malicious_denied:.1f} | {r.unauthorized_grants:.1f} | {r.unnecessary_challenges:.1f} | {r.mean_us:.2f} | {r.p95_us:.2f} |\n"
    page += """
All authentication and permission failures were blocked. Most simulated misuse passed because it can use valid credentials and was generated independently of prior behavior. Strict thresholds blocked only 1.3 additional attempts on average while adding 17.4 false denials. This workload favors lenient thresholds for lower disruption. MFA and administrator actions were simulated. These rates do not estimate malicious-day recall.

## 7. Synthetic L2 communication

[Transport results](l2.csv) for five trusted clients, six components, 180 rounds, 900 verified exchanges and 30 scheduled expiries per run. B reuses open connections. D repeats the matching transport with no employee risk input. All arms use identical payload bytes by seed. Overhead includes framing and TLS above serialized payload, excluding TCP/IP. The read hold simulates delayed application consumption on loopback. Timing varies on a shared host.

| Arm | Full | Resumed | Reused open | TLS overhead MB | No hold ms | 1 ms hold ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
"""
    for k, r in m.iterrows():
        page += f"| {k} | {r.full:.0f} | {r.resumed:.0f} | {r.open_events:.0f} | {r.overhead_bytes / 1e6:.2f} | {r.local_ms:.3f} | {r.delayed_ms:.3f} | {r.p95_ms:.3f} |\n"
    page += """
![Access and transport comparisons](workflows.png)

## 8. Complete FLMAIDS architecture

1. Five departments train parallel local trees. The trusted server aggregates updates and returns the global model. Keep authenticated links open and use verified resumption after reconnects when valid.
2. L2 uses [mutual TLS 1.3](../../scripts/secure_tls.c) with X25519 + ML-KEM-768, ML-DSA-65 certificates and AES-256-GCM. The harness checks peer identity, group, cipher and resumption before transferring model data. Invalid sessions fail closed. Scheduled expiry starts a fresh context.
3. L1 uses the previous completed day’s blend score and per-employee EWMA. Authentication and permissions gate access before allow, monitor, step-up or deny and revoke. No employee score changes department encryption.
4. These are complementary laboratory replays. Measure end-to-end latency with real identity services and production networks before deployment. The [original contributor implementations](../../README.md) and historical studies remain available.
"""
    (OUT / "README.md").write_text(page)
    figure(a, m, t)


def figure(a, m, t):
    fig, axes = plt.subplots(2, 2, figsize=(11, 6.8), layout="constrained")
    colors = ["#17577b", "#c5582c"]
    l = a[a["keys"] == "adaptive"]
    for ax, metric, title in zip(
        axes[0],
        ["false_denials", "malicious_denied"],
        ["A   Authorized requests denied", "B   Simulated misuse blocked"],
        strict=True,
    ):
        g = l.groupby("rule")[metric]
        ax.bar(
            ["Lenient", "Strict"],
            g.mean(),
            yerr=g.std(),
            capsize=4,
            color=colors,
            width=0.54,
        )
        ax.set_title(title, loc="left")
        ax.set_ylabel("Requests per run")
    for ax, field, title, scale, unit in [
        (
            axes[1, 0],
            "overhead_bytes",
            "C   Framing and TLS overhead",
            1e6,
            "MB per run",
        ),
        (axes[1, 1], "mean_ms", "D   Local exchange latency", 1, "ms per exchange"),
    ]:
        ax.bar(
            ["A", "B", "C", "D persist", "D resume"],
            m[field] / scale,
            yerr=t.groupby("mode")[field].std() / scale,
            capsize=3,
            color=["#697788", "#17577b", "#358c89", "#c5582c", "#e09249"],
        )
        ax.set_title(title, loc="left")
        ax.set_ylabel(unit)
    for ax in axes.flat:
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
        ax.margins(y=0.16)
    fig.suptitle(
        "FLMAIDS   /   Synthetic workflow evaluation     •     Mean ± SD across ten runs",
        fontsize=14,
    )
    for ext in ["png", "pdf"]:
        fig.savefig(OUT / f"workflows.{ext}", dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    report()
