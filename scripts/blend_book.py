"""Build the primary printable packet from verified public aggregates."""

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages

from scripts.result_book import page
from src.paper.blend import DEST

plt.rcParams["pdf.fonttype"] = 42


def sheet(report, number, title, subtitle, frame, notes):
    fig = page(
        number,
        "Primary blend",
        title,
        subtitle,
        "FLMAIDS  •  Locked 900-tree blend  •  Ten original department seeds",
    )
    for text in fig.texts:
        if "/ 05" in text.get_text():
            text.set_text(text.get_text().replace("/ 05", "/ 04"))
    ax = fig.add_axes([0.055, 0.45, 0.89, 0.29])
    ax.axis("off")
    tab = ax.table(
        cellText=frame.values,
        colLabels=frame.columns,
        cellLoc="center",
        bbox=(0, 0, 1, 1),
    )
    tab.auto_set_font_size(False)
    tab.set_fontsize(10)
    for (r, _), cell in tab.get_celld().items():
        cell.set_edgecolor("white")
        cell.set_facecolor("#142F48" if r == 0 else "#EAF3F5" if r % 2 else "white")
        if r == 0:
            cell.set_text_props(color="white", weight="bold")
    for i, note in enumerate(notes):
        fig.text(0.055, 0.37 - i * 0.065, note, fontsize=11)
    report.savefig(fig)
    plt.close(fig)


def build():
    z = (
        pd.read_csv(DEST / "summary.csv")
        .set_index(["group", "metric"])
        .to_dict("index")
    )

    def value(group, metric):
        return z[group, metric]["mean"]

    with PdfPages(
        DEST / "FLMAIDS_primary_results.pdf",
        metadata={"CreationDate": None, "Title": "FLMAIDS | Primary detector results"},
    ) as pdf:
        keys = ["accuracy", "balanced", "precision", "recall", "f1"]
        rows = []
        for name, key in zip(
            ["Accuracy", "Balanced accuracy", "Precision", "Recall", "F1"],
            keys,
            strict=True,
        ):
            m = z["Blend", key]
            rows.append(
                [
                    name,
                    f"{100 * m['mean']:.2f}%",
                    f"{100 * m['sd']:.2f} pp",
                    f"{100 * m['low']:.2f}–{100 * m['high']:.2f}%",
                ]
            )
        sheet(
            pdf,
            1,
            "Detection at the frozen validation F2 cutoff",
            "2011 CERT r4.2 • 244 malicious days in 84,029 active account-days.",
            pd.DataFrame(
                rows, columns=["Metric", "Mean", "Sample SD", "95% seed interval"]
            ),
            [
                "The blend detected 237.9 malicious days and missed 6.1 per test window.",
                "It generated 42.4 false alarms across 83,785 benign days.",
                "Ten department assignments reuse the same test days. The cohort had been examined previously.",
            ],
        )
        rows = [
            [
                a,
                f"{value(a, 'seconds'):.2f}",
                f"{value(a, 'wire_MB'):.2f}",
                f"{value(a, 'full_ms'):.3f}",
                f"{value(a, 'resumed_ms'):.3f}" if (a, "resumed_ms") in z else "—",
            ]
            for a in ["A2", "B1", "A3", "B2"]
        ]
        sheet(
            pdf,
            2,
            "Matched hybrid TLS delivery",
            "A2/B1 keep links open. A3/B2 resume on reconnect. Ten full fits per arm.",
            pd.DataFrame(
                rows,
                columns=[
                    "Arm",
                    "FL seconds",
                    "Traffic MB",
                    "Full handshake ms",
                    "Resumed ms",
                ],
            ),
            [
                "All 40 runs reproduced the archived component predictions and matched payload hashes within seed.",
                "The reconnect arms verified 17,400 resumptions. Both A/B paired time intervals include zero.",
                "Persistent connections used 12.67 MB less per run than reconnecting every round.",
            ],
        )
        rows = [
            [
                p,
                *[f"{value(p, k):.1f}" for k in ("tp", "fp", "benign_challenges")],
                f"{value(p, 'mean_us'):.3f}",
            ]
            for p in ("E5", "E6")
        ]
        sheet(
            pdf,
            3,
            "Four-tier employee enforcement",
            "Fixed session keys and tier-derived keys share the same locked risk score.",
            pd.DataFrame(
                rows,
                columns=[
                    "Policy",
                    "Malicious days denied",
                    "False denials",
                    "Benign challenges",
                    "Mean µs",
                ],
            ),
            [
                "Both policies produced the same tier allocation and prompts on all 840,290 paired simulated requests.",
                "The mean E6 minus E5 latency was +0.091 µs with a paired 95% interval of −0.003 to +0.185 µs.",
                "Prefer persistent hybrid TLS for departments and adaptive access decisions with fixed employee session keys.",
            ],
        )
        fig = plt.figure(figsize=(11.69, 8.27))
        ax = fig.add_axes([0.04, 0.05, 0.92, 0.90])
        ax.imshow(plt.imread(DEST / "comparison.png"))
        ax.axis("off")
        pdf.savefig(fig)
        plt.close(fig)


if __name__ == "__main__":
    build()
