"""Paired seed plots and separate component measurements."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

from src.security.report import D, order, read

out = D / "figures"
out.mkdir(exist_ok=True)
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.titlelocation": "left",
        "axes.titleweight": "bold",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.2,
        "axes.axisbelow": True,
        "pdf.fonttype": 42,
    }
)
navy, teal, orange, purple = "#204967", "#007f72", "#c26116", "#675398"


def fig(n=1, w=8, h=4):
    return plt.subplots(1, n, layout="constrained", figsize=(w, h))[1]


def save(k):
    for ext in ["png", "pdf"]:
        plt.savefig(out / f"{k}.{ext}", dpi=300)
    plt.close()


def plot(ax, d, key, cols, labels, title, unit, names=None, mul=1, log=False):
    for j, (col, label) in enumerate(zip(cols, labels)):
        g = d.groupby(key)[col].agg(["mean", "std"]) * mul
        if names:
            g = g.loc[names]
        ax.errorbar(
            np.arange(len(g)) + (j - (len(cols) - 1) / 2) * 0.18,
            g["mean"],
            yerr=g["std"],
            fmt="o",
            capsize=3,
            label=label,
            color=[navy, teal, orange][j],
        )
    ax.set(xticks=np.arange(len(g)), xticklabels=g.index, ylabel=unit, title=title)
    if log:
        ax.set_yscale("log")
    if len(cols) > 1:
        ax.legend(frameon=False, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.1))


def main():
    a = read("training")
    b = read("fresh")
    c = read("micro")
    e = read("echo").drop_duplicates(["profile", "trial"])
    plot(
        fig(),
        a,
        "profile",
        ["accuracy"],
        ["Accuracy"],
        "FedXgbBagging   /   test accuracy",
        "Correct account-days (%)",
        order,
        100,
    )
    save("accuracy")
    plot(
        fig(),
        a,
        "profile",
        ["balanced", "f1"],
        ["Balanced accuracy", "F1"],
        "Detection at locked validation cutoffs",
        "Score",
        order,
    )
    save("balanced")
    plot(
        fig(),
        c.dropna(subset=["encrypt_us"]),
        "method",
        ["encrypt_us", "decrypt_us"],
        ["Encrypt", "Decrypt"],
        "Standalone AEAD   /   four local trees",
        "Microseconds",
    )
    save("aead")
    x, y = fig(2, 12)
    plot(
        x,
        c.dropna(subset=["encap_us"]),
        "method",
        ["encap_us", "decap_us"],
        ["Encapsulate", "Decapsulate"],
        "Standalone key establishment",
        "µs (log)",
        log=True,
    )
    plot(
        y,
        e.dropna(subset=["handshake_us"]),
        "profile",
        ["handshake_us"],
        ["Handshake"],
        "Mutual TLS   /   server handshake",
        "Milliseconds",
        order[1:-1],
        0.001,
    )
    save("handshake")
    plot(
        fig(w=9),
        c.dropna(subset=["sign_us"]),
        "method",
        ["sign_us", "verify_us"],
        ["Sign", "Verify"],
        "Standalone signatures   /   four local trees",
        "Microseconds (log)",
        log=True,
    )
    save("signature")
    for k, unit, scale, title in [
        ("seconds", "Elapsed seconds", 1, "Total training time"),
        ("protocol_bytes", "Extra kB", 0.001, "Bytes beyond serialized model payloads"),
    ]:
        d = pd.concat([a.assign(kind="Persistent"), b.assign(kind="Fresh")])
        d["protocol_bytes"] = d.wire_bytes - d.payload_bytes
        wide = d.pivot(
            index=["profile", "seed"], columns="kind", values=k
        ).reset_index()
        plot(
            fig(),
            wide,
            "profile",
            ["Persistent", "Fresh"],
            ["Persistent", "Fresh per round"],
            title,
            unit,
            order,
            scale,
        )
        save(k)
    x = fig()
    f = (
        read("effects")
        .query(
            'connections=="persistent" and clients==5 and base=="S0" and outcome=="seconds" and metric=="percent"'
        )
        .set_index("profile")
        .loc[order]
    )
    x.errorbar(
        order, f["mean"], yerr=f.high - f["mean"], fmt="o", capsize=4, color=teal
    )
    x.axhline(0, color="grey", ls="--")
    x.set(
        title="Paired change in training time   /   95% t intervals",
        ylabel="Change relative to S0 (%)",
    )
    save("overhead")
    x, y = fig(2, 12)
    plot(
        x,
        a,
        "profile",
        ["cpu_pct"],
        ["CPU"],
        "Process CPU utilization",
        "% of one core",
        order,
    )
    plot(y, a, "profile", ["rss_mb"], ["RSS"], "Peak sampled memory", "RSS (MB)", order)
    save("resources")
    x = fig()
    d = pd.concat([a[a.seed.isin([17, 29, 43])], read("scale")])
    for m, color in zip(
        ["S0", "S2", "S4", "S6", "H1", "HA"],
        ["gray", navy, teal, orange, purple, "#a62f51"],
    ):
        g = d[d.profile == m].groupby("clients").seconds.agg(["mean", "std"])
        x.errorbar(
            g.index,
            g["mean"],
            yerr=g["std"],
            label=m,
            marker="o",
            color=color,
            capsize=3,
        )
    x.set(
        xticks=[3, 5, 7, 10],
        title="Department scaling   /   three paired seeds",
        xlabel="Clients",
        ylabel="Elapsed seconds",
    )
    x.legend(ncol=2)
    save("scale")
    x = fig()
    x.boxplot(
        [a[a.profile == m].seconds for m in order], tick_labels=order, showfliers=False
    )
    for i, m in enumerate(order):
        x.scatter(
            i + 1 + np.linspace(-0.09, 0.09, 10),
            a[a.profile == m].seconds,
            color=teal,
            s=14,
        )
    x.set(title="Persistent connections   /   every seed", ylabel="Training seconds")
    save("distribution")
    x = fig()
    for m, g in c.dropna(subset=["encrypt_us"]).groupby("method"):
        z = g.groupby("payload_bytes").encrypt_us.agg(["mean", "std"])
        x.errorbar(z.index, z["mean"], yerr=z["std"], marker="o", capsize=3, label=m)
    x.set(
        title="Standalone encryption of serialized tree updates",
        xlabel="JSON update size (bytes)",
        ylabel="Microseconds",
    )
    x.legend()
    save("size")
    x, y = fig(2, 12, 4.6)
    table = a.groupby("profile").mean(numeric_only=True)
    for ax, col, label, mul in [
        (x, "accuracy", "Accuracy (%)", 100),
        (y, "wire_bytes", "TLS or plain traffic (MB)", 1e-6),
    ]:
        for i, m in enumerate(order):
            row = table.loc[m]
            ax.scatter(row.seconds, row[col] * mul, label=m, marker="o", s=52)
        ax.set(
            xlabel="Mean training seconds",
            ylabel=label,
            title="Equal accuracy" if ax == x else "Time and communication cost",
        )
    x.set_ylim(99.88, 99.95)
    x.ticklabel_format(useOffset=False, axis="y")
    y.legend(ncol=2, fontsize=8)
    save("pareto")
    x = fig(w=9, h=5)
    d = read("properties").set_index("profile").T
    x.imshow(d.to_numpy(int), aspect="auto", cmap=ListedColormap(["#eaf0f4", teal]))
    x.grid(False)
    x.set(
        xticks=range(len(d.columns)),
        xticklabels=d.columns,
        yticks=range(len(d)),
        yticklabels=d.index,
        title="Configured security properties   /   lab scope",
    )
    for (i, j), v in np.ndenumerate(d.values):
        x.text(
            j,
            i,
            "Yes" if v else "No",
            color="white" if v else navy,
            ha="center",
            va="center",
        )
    save("properties")
    x = fig(h=5)
    d = read("checks")
    g = pd.crosstab(
        d.test.str.split("[").str[0].str.replace("test_", "").str.replace("_", " "),
        d.result,
    )
    g.plot.barh(stacked=True, ax=x, color=[teal if k == "pass" else orange for k in g])
    x.set(title="Security checks   /   executed cases", xlabel="Test count", ylabel="")
    save("tests")
    x, y = fig(2, 11)
    plot(
        x,
        read("alpha"),
        "alpha",
        ["f1"],
        ["F1"],
        "EWMA selection on validation days",
        "F1",
    )
    x.set_xlabel("Alpha")
    plot(
        y,
        read("policy"),
        "policy",
        ["latency_us"],
        ["Latency"],
        "Prepared request including inference",
        "Mean µs",
    )
    save("access")


if __name__ == "__main__":
    main()
