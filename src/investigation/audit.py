"""Frozen data checks. Intent labels are used only for counts and diagnostics."""

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.application.core import DATA, matrix
from src.departments.generate import FEATURES, PROFILES, SOURCES, VALID, simulate, split
from src.investigation.evaluate import write
from src.investigation.features import channels


def run():
    users = set()
    rows = []
    dist = []
    pool = []
    for site in PROFILES:
        f = pd.read_csv(DATA / f"{site}.csv", parse_dates=["date", "timestamp"])
        pd.testing.assert_frame_equal(f, simulate(site), check_dtype=False)
        assert users.isdisjoint(f.user)
        users.update(f.user)
        assert f.department.eq(site).all() and f.date.is_monotonic_increasing
        assert not f.isna().any().any() and not f.duplicated(["user", "date"]).any()
        assert (
            f.label.eq(f.scenario.gt(0)).all()
            and f.timestamp.dt.normalize().eq(f.date).all()
        )
        assert f[FEATURES].ge(0).all().all()
        assert all(f[k + "_offhours"].le(f[k]).all() for k in SOURCES)
        assert f.Logon.eq(f.Logoff).all() and f.logon.eq(2 * f.Logon).all()
        assert f.Connect.eq(f.Disconnect).all() and f.device.eq(2 * f.Connect).all()
        x = matrix(f, "augmented")
        assert x.shape == (len(f), 162) and np.isfinite(x).all()
        for boundary in [VALID, "2025-10-01", "2025-11-01"]:
            g = f[f.date < boundary].assign(label=0, scenario=0)
            np.testing.assert_array_equal(x[: len(g)], matrix(g, "augmented"))
        prior = f.groupby("user").label.shift(fill_value=0)
        f["previous_positive"] = prior
        f["period"] = split(f.date)
        f["late_share"] = f[[k + "_offhours" for k in SOURCES]].sum(axis=1) / f[
            SOURCES
        ].sum(axis=1).clip(lower=1)
        f["attachment_rate"] = f.attachments / (1 + f.email)
        z = channels(f)
        for k in ["off_z", "transfer_joint", "mail_joint", "web_joint"]:
            f[k] = z[k]
        pool.append(f)
    for site, f in [(f.department.iloc[0], f) for f in pool] + [
        ("All", pd.concat(pool))
    ]:
        for period, d in f.groupby("period"):
            n = d.label.sum()
            rows.append(
                dict(
                    site=site,
                    period=period,
                    employees=d.user.nunique(),
                    days=len(d),
                    positive=n,
                    negative=len(d) - n,
                    prevalence=n / len(d),
                    negative_per_positive=(len(d) - n) / n,
                    first=((d.label == 1) & (d.previous_positive == 0)).sum(),
                    missing=d.isna().sum().sum(),
                    duplicates=d.duplicated(["user", "date"]).sum(),
                    **{f"scenario{k}": (d.scenario == k).sum() for k in (1, 2, 3)},
                )
            )
            for k in FEATURES + [
                "late_share",
                "attachment_rate",
                "off_z",
                "transfer_joint",
                "mail_joint",
                "web_joint",
            ]:
                b = d[k][d.label == 0]
                m = d[k][d.label == 1]
                dist.append(
                    {
                        "site": site,
                        "period": period,
                        "feature": k,
                        "benign_q25": b.quantile(0.25),
                        "benign_median": b.median(),
                        "benign_q75": b.quantile(0.75),
                        "benign_q95": b.quantile(0.95),
                        "malicious_q25": m.quantile(0.25),
                        "malicious_median": m.median(),
                        "malicious_q75": m.quantile(0.75),
                        "malicious_within_benign95": (m <= b.quantile(0.95)).mean(),
                        "auc": roc_auc_score(d.label, d[k]),
                    }
                )
    write("quality", rows)
    write("distributions", dist)
    print(len(users), "distinct employees, all input checks passed")


if __name__ == "__main__":
    run()
