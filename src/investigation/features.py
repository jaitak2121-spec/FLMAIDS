"""Department-local contrasts. Current counts are available at day end."""

import numpy as np
import pandas as pd

from src.departments.generate import SOURCES


def channels(f):
    if (
        not f.date.is_monotonic_increasing
        or f.duplicated(["user", "date"]).any()
        or f.department.nunique() != 1
    ):
        raise ValueError(
            "One department in chronological order with unique active days required"
        )
    u = f.user
    z = f[SOURCES + ["attachments"]].astype("float64")
    z["total"] = z[SOURCES].sum(axis=1)
    z["off"] = f[[s + "_offhours" for s in SOURCES]].sum(axis=1)
    past = z.groupby(u).cumsum() - z
    # All site estimates end on the previous calendar date, including for tied dates.
    daily = z.groupby(f.date).sum()
    ds = daily.cumsum().shift(fill_value=0)
    size = f.groupby("date").size().cumsum().shift(fill_value=0)
    base = ds.div(size.clip(lower=1), axis=0).reindex(f.date).set_axis(f.index)
    n = f.groupby("user").cumcount()
    mean = (past + 5 * base).div(n + 5, axis=0)
    rate = (mean.off + 0.25) / (mean.total + 1)
    share = (z.off + 0.25) / (z.total + 1)

    def signed(x, b):
        return 2 * (np.sqrt(x + 0.375) - np.sqrt(b + 0.375))

    out = pd.DataFrame(index=f.index)
    out["off_shift"] = share - rate
    out["off_z"] = (share - rate) / np.sqrt(
        rate * (1 - rate) / (1 + z.total) + 0.25 * rate**2 + 0.0001
    )
    out["off_excess"] = signed(z.off, z.total * rate)
    out["excess_per_message"] = signed(
        z.attachments, z.email * (mean.attachments + 0.2) / (mean.email + 0.5)
    )
    out["removable"] = signed(z.device / 2, mean.device / 2)
    out["sessions"] = signed(z.logon / 2, mean.logon / 2)
    # Normalize by other channels to separate a heavy day from an unusual mix.
    scale = (z[["file", "http", "email"]] + 1) / (mean[["file", "http", "email"]] + 1)
    for k in scale:
        others = scale.drop(columns=k)
        out[k + "_shift"] = signed(z[k], mean[k] * np.sqrt(others.prod(axis=1)))
        out[k + "_level"] = signed(z[k], mean[k])
    # Estimate departures from the site's normal schedule and transfer intensities.
    out["site_off"] = share - (base.off + 0.25) / (base.total + 1)
    out["site_att"] = signed(
        z.attachments, z.email * (base.attachments + 0.2) / (base.email + 0.5)
    )
    out["site_device"] = signed(z.device / 2, base.device / 2)
    out["weekend"] = f.date.dt.day_of_week.ge(5).astype(float)
    out["month_end"] = f.date.dt.day.ge(26).astype(float)
    out["gap"] = f.groupby("user").date.diff().dt.days.fillna(0).clip(0, 14)
    out.loc[n < 5] = 0
    for k, a, b in [
        ("transfer", "file_shift", "removable"),
        ("mail", "email_shift", "excess_per_message"),
        ("web", "http_shift", "sessions"),
    ]:
        intensity = out[a].clip(lower=0) + out[b].clip(lower=0)
        out[k + "_joint"] = np.sqrt(intensity * out.off_z.clip(lower=0))
    joint = out[
        [
            "transfer_joint",
            "mail_joint",
            "web_joint",
            "off_z",
            "off_shift",
            "excess_per_message",
            "sessions",
            "removable",
            "file_shift",
            "http_shift",
        ]
    ]
    prev = joint.groupby(u).shift().fillna(0)
    older = joint.groupby(u).shift(2).fillna(0)
    return pd.concat(
        [
            out,
            prev.add_prefix("prior_"),
            np.minimum(joint, prev).add_prefix("both_"),
            (joint + prev + older).add_prefix("sum3_"),
        ],
        axis=1,
    ).astype("f")
