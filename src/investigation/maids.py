"""Crosswalk to the supplied MAIDS paper, sections 5–7, Tables 4 and 5."""

import pandas as pd

from src.application.report import OUT


def compare(data, sec):
    def pair(study, metric):
        return " / ".join(
            f"{100 * v:.2f}" for v in data[study].groupby("method")[metric].mean()
        )

    rows = [
        (
            "Unit",
            "Extended CERT r4.2. 10,000 agents, three categories including unknown.",
            "CERT r4.2 active account-days. Binary same-account event labels.",
            "506 employees in five independently simulated departments. Binary active days.",
        ),
        (
            "Class mix",
            "Per-class test counts and treatment of unknown in metrics unclear.",
            "244 of 84,029 test days malicious.",
            "154 of 22,094 test days malicious.",
        ),
        (
            "Features",
            "Current requests and historical eligibility, access limits, leaks and permissions.",
            "Six feature configurations with personal history and day-end metadata.",
            "111 local inputs including prior levels, load residuals and repeated channel changes.",
        ),
        (
            "Preparation",
            "Cleaning, one-hot coding and min-max scaling before the split in Eq. 12. Fit scope unclear.",
            "Chronological, account-local features. No account IDs or future labels in inputs.",
            "Day-end counts and prior active days. No hidden campaign state in predictors.",
        ),
        (
            "Learning",
            "Centralized XC-MAP with XGBoost and periodic retraining.",
            "Five clients, 900 trees each strategy, 180 rounds or 900 visits.",
            "Five clients, 240 trees per strategy, 48 rounds or 240 visits.",
        ),
        (
            "Evaluation",
            "Supervised train/test. Temporal boundaries and matched seed runs unspecified.",
            "Before Nov 2010, Nov–Dec validation and 2011 test. Ten assignments.",
            "Jan–Aug 2025, Sep–Oct validation and Nov–Dec test. Five model seeds.",
        ),
        (
            "Operating rule",
            "Eligibility checks include access frequency. Final classifier cutoff not specified.",
            "Validation F1 calibration, EWMA .75 and validation F2 cutoff.",
            "Raw validation F1 cutoff. EWMA .25 for the separate access gate.",
        ),
        (
            "Accuracy (%)",
            "95.55",
            pair("CERT", "accuracy"),
            pair("Clients", "accuracy"),
        ),
        (
            "Balanced (%)",
            "Not established",
            pair("CERT", "balanced_accuracy"),
            pair("Clients", "balanced_accuracy"),
        ),
        (
            "Precision (%)",
            "95.30",
            pair("CERT", "precision"),
            pair("Clients", "precision"),
        ),
        (
            "Recall (%)",
            "95.50 in Table 4, 95.30 in Table 5",
            pair("CERT", "recall"),
            pair("Clients", "recall"),
        ),
        ("F1 (%)", "95.20", pair("CERT", "f1"), pair("Clients", "f1")),
        (
            "Cost",
            "Complexity O(tmxyN). No matched federated byte or timing study.",
            "Measured local fit, batch inference, serialized traffic and RSS.",
            "Same metrics plus 21 measured secure Bagging runs.",
        ),
        (
            "Trust",
            "Entities treated as untrusted.",
            "Trusted training participants. Employee risk is the target.",
            "Trusted departments and coordinator. TLS protects updates in transit.",
        ),
    ]
    assert len(sec) == 21
    pd.DataFrame(
        rows, columns=["Item", "MAIDS", "FLMAIDS CERT", "FLMAIDS simulation"]
    ).to_csv(OUT / "maids.csv", index=False)
    with (OUT / "maids.tex").open("w") as f:
        f.write(r"""\begin{table*}[!htbp]
\centering\footnotesize
\caption{Different evaluation protocols. FLMAIDS pairs are Bagging / Cyclic. MAIDS values are transcribed from Gupta et al., Tables 4--5.}
\begin{tabularx}{\textwidth}{p{.135\textwidth}XXX}
\hline Item & MAIDS & FLMAIDS CERT & FLMAIDS simulation \\ \hline
""")
        for row in rows:
            f.write(
                " & ".join(x.replace("%", r"\%").replace("–", "--") for x in row)
                + r" \\[3pt]"
                + "\n"
            )
        f.write(r"\hline\end{tabularx}\end{table*}" + "\n")
