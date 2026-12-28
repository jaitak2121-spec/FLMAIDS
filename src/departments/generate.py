"""Independent employee-day simulations. No input data files."""

from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path("synthetic/departments")
ROOT = 20260701
# staff, weekend attendance, files, web, USB mounts, sessions, mails,
# attachments/mail, after-hours share, incident starts/1000, incident mix
PROFILES = {
    "HR": (48, 0.025, 28, 72, 0.14, 1.3, 34, 0.36, 0.032, 2.6, (0.35, 0.50, 0.15)),
    "Finance": (72, 0.06, 52, 51, 0.09, 1.6, 22, 0.42, 0.055, 3.0, (0.50, 0.35, 0.15)),
    "IT": (96, 0.21, 36, 148, 0.65, 3.7, 15, 0.18, 0.18, 3.6, (0.22, 0.13, 0.65)),
    "Operations": (
        165,
        0.48,
        18,
        48,
        0.46,
        2.4,
        11,
        0.16,
        0.29,
        2.3,
        (0.50, 0.18, 0.32),
    ),
    "Sales": (125, 0.10, 15, 115, 0.18, 1.8, 47, 0.24, 0.10, 3.3, (0.18, 0.62, 0.20)),
}
SOURCES = ["file", "http", "device", "logon", "email"]
FEATURES = (
    SOURCES
    + [x + "_offhours" for x in SOURCES]
    + ["Logon", "Logoff", "Connect", "Disconnect", "mail_bytes", "attachments"]
)
VALID = "2025-09-01"
TEST = "2025-11-01"


def split(dates):
    return np.where(
        dates < VALID, "train", np.where(dates < TEST, "validation", "test")
    )


def simulate(name, seed=ROOT):
    n, weekend, files, web, usb, sessions, mails, att, late, hazard, mix = PROFILES[
        name
    ]
    streams = np.random.SeedSequence([seed, list(PROFILES).index(name)]).spawn(3)
    schedule, latent, obs = map(np.random.default_rng, streams)
    dates = pd.date_range("2025-01-01", "2025-12-31")
    present = (
        schedule.random((len(dates), n))
        < np.where(dates.day_of_week < 5, 0.92, weekend)[:, None]
    )
    day, who = np.nonzero(present)
    size = len(who)
    # Intent arises before emissions. Campaigns persist only across active days.
    state = np.zeros(n, int)
    remaining = np.zeros(n, int)
    scenario = np.zeros(size, int)
    for i, u in enumerate(who):
        if not remaining[u] and latent.random() < hazard / 1000:
            state[u] = latent.choice([1, 2, 3], p=mix)
            remaining[u] = latent.integers(1, 5)
        if remaining[u]:
            scenario[i] = state[u]
            remaining[u] -= 1
    # Legitimate bulk work shares the same observation model as misuse.
    activity = np.where(
        scenario > 0,
        scenario,
        obs.choice([0, 1, 2, 3], size, p=[0.972, 0.010, 0.010, 0.008]),
    )
    strength = obs.lognormal(-0.1, 0.55, size) * np.where(scenario > 0, 1, 0.47)
    copy, send, admin = [strength * (activity == k) for k in [1, 2, 3]]
    load = obs.lognormal(-0.06, 0.34, n)[who] * obs.lognormal(-0.045, 0.30, size)
    month_end = (dates[day].day >= 26) & (name == "Finance")
    load *= 1 + 0.45 * month_end
    off = np.clip(
        late * obs.lognormal(-0.12, 0.5, size)
        + 0.12 * copy
        + 0.09 * send
        + 0.23 * admin,
        0.001,
        0.94,
    )
    mounts = obs.poisson(usb * load + 2.8 * copy + 0.4 * admin)
    logons = 1 + obs.poisson((sessions - 1) * load + 4 * admin)
    email = obs.poisson(mails * load + 19 * send)
    attachments = obs.poisson(att * email + 10 * send * (email > 0))
    counts = {
        "file": obs.poisson(files * load + 85 * copy + 25 * admin + 12 * send),
        "http": obs.poisson(web * load + 130 * admin + 25 * send),
        "device": 2 * mounts,
        "logon": 2 * logons,
        "email": email,
    }
    d = pd.DataFrame(
        {
            "user": [f"{name}-{u + 1:04}" for u in who],
            "department": name,
            "date": dates[day],
            "timestamp": dates[day] + pd.Timedelta(hours=23, minutes=59, seconds=59),
            **counts,
            **{k + "_offhours": obs.binomial(v, off) for k, v in counts.items()},
            "Logon": logons,
            "Logoff": logons,
            "Connect": mounts,
            "Disconnect": mounts,
            "mail_bytes": obs.poisson(
                email * 2800 + attachments * obs.lognormal(11.4, 0.72, size)
            ),
            "attachments": attachments,
            "scenario": scenario,
        }
    )
    d["label"] = (scenario > 0).astype(int)
    return d


if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    for name in PROFILES:
        df = simulate(name)
        df.to_csv(DATA / f"{name}.csv", index=False)
        print(name, len(df), df.groupby(split(df.date)).label.sum().to_dict())
