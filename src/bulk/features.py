"""End-of-active-day observations. No state from the label or simulator."""

import numpy as np
import pandas as pd

from src.departments.generate import FEATURES


def earlier(x, date):
    """Local moments with an entire day embargo, including all row ties."""
    daily = x.groupby(date).sum()
    return daily.cumsum().shift(fill_value=0).reindex(date).set_axis(x.index)


def build(f):
    if (
        not f.date.is_monotonic_increasing
        or f.duplicated(["user", "date"]).any()
        or f.user.str.split("-").str[0].nunique() != 1
    ):
        raise ValueError("Require unique, ordered dates for one site")
    user = f.user
    z = f[["file", "http", "email", "Connect", "Logon", "attachments"]].astype(float)
    z["Logon"] -= 1
    z["off"] = f[FEATURES[5:10]].sum(axis=1)
    z["total"] = f[FEATURES[:5]].sum(axis=1)
    n = f.groupby("user").cumcount()
    count = earlier(pd.Series(1.0, index=f.index), f.date)
    local = earlier(z, f.date).div(count.clip(lower=1), axis=0)
    # Eight department-days of shrinkage for employees with short history.
    mu = ((z.groupby(user).cumsum() - z) + 8 * local).div(n + 8, axis=0)
    peer = pd.DataFrame(index=f.index)
    for k in z:
        peer[k + "_peer"] = (z[k] - local[k]) / np.sqrt(1 + local[k])
    peer["late_rate"] = local.off / (1 + local.total)
    peer["usb_rate"] = local.Connect
    peer["message_rate"] = local.email
    peer["files_rate"] = local.file
    peer.loc[count == 0] = 0
    # Estimate contemporaneous load from other channels, discount normal volume.
    out = pd.DataFrame(index=f.index)

    def surprise(k, e):
        return 2 * (np.sqrt(z[k] + 0.375) - np.sqrt(e + 0.375))

    def volume(*cols):
        c = list(cols)
        return (z[c].sum(axis=1) + 3) / (mu[c].sum(axis=1) + 3)

    copy = volume("http", "email")
    mail = volume("file", "http")
    web = volume("email")
    expected = {
        "file": mu.file * copy,
        "Connect": mu.Connect * copy,
        "email": mu.email * mail,
        "attachments": z.email * (mu.attachments + 0.1) / (mu.email + 0.5),
        "http": mu.http * web,
        "Logon": mu.Logon * web,
        "off": z.total * (mu.off + 0.25) / (mu.total + 1),
    }
    for k, e in expected.items():
        out[k + "_residual"] = surprise(k, e)
        out[k + "_extra"] = z[k] - e
    out["late_fraction"] = z.off / (1 + z.total) - mu.off / (1 + mu.total)
    out["expected_late"] = mu.off / (1 + mu.total)
    out["usb_delta"] = z.Connect - z.Connect.groupby(user).shift().fillna(0)
    out["file_delta"] = z.file - z.file.groupby(user).shift().fillna(0)
    out["hours_delta"] = out.late_fraction - out.late_fraction.groupby(
        user
    ).shift().fillna(0)
    out.loc[count == 0] = 0
    # Standardize against previous site observations, clipping only for the moments.
    pairs = [
        ("transfer", "file", "Connect"),
        ("mail", "email", "attachments"),
        ("sessions", "http", "Logon"),
    ]
    v = out.filter(regex="_residual$").copy()
    limited = v.clip(-3, 3)
    mean = earlier(limited, f.date).div(count.clip(lower=1), axis=0)
    var = earlier(limited**2, f.date).div(count.clip(lower=1), axis=0) - mean**2
    scaled = (v - mean) / np.sqrt(var.clip(lower=0.25))
    late = scaled.off_residual.clip(lower=0)
    for name, a, b in pairs:
        left, right = [scaled[k + "_residual"] for k in [a, b]]
        active = left.clip(lower=0) + right.clip(lower=0)
        joint = active + late
        last = joint.groupby(user).shift().fillna(0)
        older = joint.groupby(user).shift(2).fillna(0)
        out[name + "_both"] = np.minimum(left, right)
        out[name + "_level"] = joint
        out[name + "_repeat"] = np.minimum(last, joint)
        out[name + "_change"] = joint - last
        out[name + "_history"] = last + older
    out["peak"] = out.filter(regex="_level$").max(axis=1)
    out["persistence"] = out.filter(regex="_repeat$").max(axis=1)
    out["prior_peak"] = out.peak.groupby(user).shift().fillna(0)
    return peer.astype("f"), pd.concat([peer, out], axis=1).astype("f")
