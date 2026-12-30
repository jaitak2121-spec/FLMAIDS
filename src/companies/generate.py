"""Separate stochastic employers. No input dataset or model predictions."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.departments.generate import FEATURES, split

DATA = Path("synthetic/companies_v1")
SEED = 240601
REPLAY = 240602
# Stable stream id, industry, employees, weekend, technical share, files/web/mail,
# removable use, after hours, partner activity, bulk work, incident starts per 1k days
FIRMS = {
    "Aster": (
        11,
        "Healthcare",
        116,
        0.46,
        0.15,
        34,
        72,
        19,
        0.12,
        0.24,
        0.06,
        0.026,
        2.7,
    ),
    "Birch": (23, "Finance", 82, 0.08, 0.23, 53, 60, 36, 0.08, 0.06, 0.09, 0.041, 2.4),
    "Cobalt": (
        37,
        "Software",
        94,
        0.19,
        0.70,
        36,
        148,
        21,
        0.37,
        0.14,
        0.17,
        0.033,
        3.1,
    ),
    "Drift": (
        43,
        "Logistics",
        158,
        0.56,
        0.10,
        18,
        55,
        12,
        0.46,
        0.28,
        0.20,
        0.028,
        3.4,
    ),
    "Elm": (
        59,
        "Consulting",
        56,
        0.11,
        0.29,
        23,
        102,
        49,
        0.17,
        0.11,
        0.28,
        0.047,
        2.9,
    ),
}
EXTRA = [
    "restricted_files",
    "external_messages",
    "new_destinations",
    "unmanaged_mounts",
    "new_device",
    "permission_failures",
    "change_ticket",
]


def simulate(name, seed=SEED):
    (
        key,
        industry,
        n,
        weekend,
        tech,
        files,
        web,
        mails,
        usb,
        late,
        partners,
        bulk,
        hazard,
    ) = FIRMS[name]
    people, schedule, intent, work, log = map(
        np.random.default_rng, np.random.SeedSequence([seed, key]).spawn(5)
    )
    dates = pd.date_range("2025-01-01", "2025-12-31")
    role = people.random(n) < tech
    productivity = people.lognormal(-0.08, 0.4, n)
    attendance = np.where(dates.day_of_week < 5, 0.91, weekend)
    day, u = np.nonzero(schedule.random((len(dates), n)) < attendance[:, None])
    size = len(day)
    # Intent and duration are sampled before telemetry. No threshold defines ground truth.
    remaining = np.zeros(n, int)
    campaign = np.zeros(n, int)
    truth = np.zeros(size, int)
    for i, j in enumerate(u):
        if not remaining[j] and intent.random() < hazard / 1000:
            remaining[j] = intent.integers(1, 5)
            campaign[j] = intent.choice(
                [1, 2, 3], p=[0.35, 0.2, 0.45] if role[j] else [0.42, 0.46, 0.12]
            )
        if remaining[j]:
            truth[i] = campaign[j]
            remaining[j] -= 1
    # Both legitimate and malicious work use the same three underlying channels.
    month = (dates[day].day >= 26) & (industry == "Finance")
    batch = work.random(size) < bulk * (1 + month)
    normal = np.where(batch, work.choice([1, 2, 3], size, p=[0.41, 0.38, 0.21]), 0)
    action = np.where(truth > 0, truth, normal)
    scale = work.lognormal(-0.1, 0.58, size) * np.where(truth > 0, 1, 0.53)
    copy, send, admin = [scale * (action == k) for k in [1, 2, 3]]
    # Imperfect operational context. Unscheduled benign work and misuse of
    # scheduled jobs both occur. Never export the hidden work order or intensity.
    scheduled = work.random(size) < np.where(
        truth > 0, 0.18, np.where(batch, 0.81, 0.04)
    )
    outside = work.random(size) < np.where(scheduled, 0.09, 0.52)
    techday = role[u]
    load = productivity[u] * work.lognormal(-0.045, 0.3, size) * (1 + 0.38 * month)
    share = np.clip(
        late * work.lognormal(-0.12, 0.5, size)
        + (0.12 * copy + 0.09 * send + 0.23 * admin) * (0.55 + 0.55 * outside),
        0.001,
        0.95,
    )
    connects = log.poisson(usb * load * (1 + 0.6 * techday) + 2.8 * copy + 0.4 * admin)
    sessions = 1 + log.poisson((0.6 + 1.1 * techday) * load + 4 * admin)
    email = log.poisson(mails * load + 19 * send)
    att = log.poisson(0.28 * email + 10 * send * (email > 0))
    counts = {
        "file": log.poisson(files * load + 85 * copy + 25 * admin + 12 * send),
        "http": log.poisson(web * load + 130 * admin + 25 * send),
        "device": 2 * connects,
        "logon": 2 * sessions,
        "email": email,
    }
    # All context measurements depend on the operation, never directly on truth.
    transfer = copy + send
    novelty = outside * (1 - scheduled.astype(float))
    ext = log.binomial(
        email, np.clip(partners + 0.33 * send * (0.4 + novelty), 0, 0.96)
    )
    obs = {
        "restricted_files": log.binomial(
            counts["file"], np.clip(0.06 + 0.06 * techday + 0.28 * transfer, 0.01, 0.85)
        ),
        "external_messages": ext,
        "new_destinations": log.binomial(
            ext, np.clip(0.04 + 0.48 * send * novelty, 0, 0.9)
        ),
        "unmanaged_mounts": log.binomial(
            connects, np.clip(0.06 + 0.46 * copy * novelty, 0, 0.9)
        ),
        "new_device": log.binomial(
            1, np.clip(0.025 + 0.24 * admin * (0.35 + novelty), 0, 0.85)
        ),
        "permission_failures": log.poisson(
            0.035 + 0.045 * techday + (0.12 + novelty) * (1.9 * admin + 0.65 * transfer)
        ),
        "change_ticket": log.binomial(1, np.where(scheduled, 0.91, 0.035)),
    }
    f = pd.DataFrame(
        {
            "company": name,
            "user": [f"{name}-{i + 1:04}" for i in u],
            "date": dates[day],
            **counts,
            **{k + "_offhours": log.binomial(v, share) for k, v in counts.items()},
            "Logon": sessions,
            "Logoff": sessions,
            "Connect": connects,
            "Disconnect": connects,
            "mail_bytes": log.poisson(
                email * 2800 + att * log.lognormal(11.4, 0.72, size)
            ),
            "attachments": att,
            **obs,
            "scenario": truth,
            "label": (truth > 0).astype(int),
        }
    )
    f["split"] = split(f.date)
    return f[
        ["company", "user", "date", *FEATURES, *EXTRA, "split", "scenario", "label"]
    ]


def generate(folder):
    folder.mkdir(parents=True, exist_ok=False)
    summary = []
    for firm in FIRMS:
        frame = simulate(firm)
        frame.to_csv(folder / f"{firm}.csv", index=False)
        for part, g in frame.groupby("split", sort=False):
            summary.append(
                {
                    "company": firm,
                    "industry": FIRMS[firm][1],
                    "split": part,
                    "employees": g.user.nunique(),
                    "days": len(g),
                    "positive": g.label.sum(),
                    "prevalence": g.label.mean(),
                }
            )
    pd.DataFrame(summary).to_csv(folder / "counts.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path, default=DATA)
    generate(parser.parse_args().folder)
