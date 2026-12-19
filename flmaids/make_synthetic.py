"""Generate a realistic CMU-CERT-r4.2-schema dataset for experimental benchmarking.

Mirrors the exact r4.2 file layout (`logon.csv`, `device.csv`, `file.csv`, `email.csv`,
`http.csv`, `psychometric.csv`, `LDAP/*.csv`, and `answers/insiders.csv` + `r4.2-{1,2,3}/`)
AND reproduces r4.2's five core Federated Learning challenges:
  1. Heavy-tailed tabular behavioral counts + occasional benign noise/false-alarm triggers
  2. Extreme class imbalance (~0.6% - 1.0% malicious user-days)
  3. Quantity skew across 6 LDAP functional units (Manufacturing 32% vs IT Admin 8%)
  4. Feature & Scenario Non-IID skew:
       - Scenario 1 (after-hours USB + leak/cloud upload): Research & Finance
       - Scenario 2 (job-hunting + external email attachment + USB): Sales & Manufacturing
       - Scenario 3 (IT Admin keylogger .exe + multi-PC lateral logon + zip): ONLY IT_Administration
       - Zero-insider silo: Human_Resources has 0 insiders!
  5. Temporal behavioral shift (insiders act normal most days, turn malicious in 8-14 day windows)

Usage:
    python -m flmaids.make_synthetic --out data/synthetic
"""
import argparse
import os
import random
from collections import defaultdict
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

# (unit_name, share_of_users, normal_profile)
ORG_SPECS = [
    ("Manufacturing",            0.30, dict(usb_p=0.06, ext_mail_p=0.08, exe_p=0.01, files=4,  mails=4,  http=16)),
    ("Sales_And_Marketing",      0.24, dict(usb_p=0.05, ext_mail_p=0.30, exe_p=0.01, files=5,  mails=10, http=24)),
    ("Research_And_Engineering", 0.18, dict(usb_p=0.10, ext_mail_p=0.12, exe_p=0.06, files=9,  mails=6,  http=26)),
    ("Finance",                  0.12, dict(usb_p=0.04, ext_mail_p=0.15, exe_p=0.01, files=7,  mails=8,  http=18)),
    ("IT_Administration",        0.08, dict(usb_p=0.18, ext_mail_p=0.10, exe_p=0.22, files=8,  mails=5,  http=22)),
    ("Human_Resources",          0.08, dict(usb_p=0.03, ext_mail_p=0.25, exe_p=0.01, files=5,  mails=9,  http=18)),
]


def main(out, n_users=240, n_days=120, seed=42):
    rng = random.Random(seed)
    np.random.seed(seed)
    raw, ans = os.path.join(out, "r4.2"), os.path.join(out, "answers")
    os.makedirs(os.path.join(raw, "LDAP"), exist_ok=True)

    users, unit_of, prof_of = [], {}, {}
    idx = 0
    for uname, frac, prof in ORG_SPECS:
        k = max(int(round(n_users * frac)), 8)
        for _ in range(k):
            u = f"U{chr(65 + idx % 26)}{chr(65 + (idx // 26) % 26)}{1000 + idx}"
            users.append(u)
            unit_of[u] = uname
            prof_of[u] = prof
            idx += 1
    n_users = len(users)
    pc_of = {u: f"PC-{1000 + i}" for i, u in enumerate(users)}
    all_pcs = list(pc_of.values())
    start = datetime(2010, 1, 4)

    # Assign insiders with realistic scenario-to-department skew across train/val/test time spans
    by_unit = defaultdict(list)
    for u in users:
        by_unit[unit_of[u]].append(u)

    insider_plan = [
        # (org_unit, scenario, count, day_ranges_for_train_and_test)
        ("Research_And_Engineering", 1, 4, [(20, 35), (45, 65), (75, 85), (95, 108)]),
        ("Finance",                  1, 3, [(25, 40), (60, 75), (96, 110)]),
        ("Sales_And_Marketing",      2, 5, [(18, 32), (42, 58), (68, 82), (92, 106), (100, 114)]),
        ("Manufacturing",            2, 5, [(22, 36), (50, 64), (72, 84), (94, 108), (102, 115)]),
        ("IT_Administration",        3, 4, [(24, 38), (52, 68), (74, 86), (96, 112)]),
        # Human_Resources intentionally has 0 insiders!
    ]

    scen_of, window_of, neurotic_boost = {}, {}, {}
    for uname, scen, cnt, spans in insider_plan:
        chosen = rng.sample(by_unit[uname], min(cnt, len(by_unit[uname])))
        for u, (lo, hi) in zip(chosen, spans):
            scen_of[u] = scen
            dur = rng.randint(7, 11)
            d0 = rng.randint(lo, max(lo, hi - dur))
            window_of[u] = (d0, dur)
            neurotic_boost[u] = rng.randint(10, 22)

    logon, device, file_, email, http = [], [], [], [], []
    mal = defaultdict(list)
    cnt = [0]

    def eid():
        cnt[0] += 1
        return f"{{{cnt[0]:08d}}}"

    def ts(day, h, m=None):
        h = max(0, min(23, int(h)))
        return (start + timedelta(
            days=day, hours=h,
            minutes=m if m is not None else rng.randint(0, 59),
            seconds=rng.randint(0, 59),
        )).strftime("%m/%d/%Y %H:%M:%S")

    def rec(lst, row, u=None, is_mal=False):
        lst.append(row)
        if is_mal and u is not None:
            mal[u].append(row)

    benign_sites = ["google.com", "news.com", "dtaa.com", "weather.com", "wikipedia.org", "stackoverflow.com"]
    job_sites = ["indeed.com", "monster.com", "careerbuilder.com", "linkedin.com/jobs", "simplyhired.com"]
    cloud_sites = ["dropbox.com", "drive.google.com", "wetransfer.com", "mega.nz"]

    for d in range(n_days):
        weekend = (start + timedelta(days=d)).weekday() >= 5
        for u in users:
            prof = prof_of[u]
            bad = u in scen_of and window_of[u][0] <= d < window_of[u][0] + window_of[u][1]
            s = scen_of.get(u, 0)

            # Weekend attendance: rare for normal days, elevated for Scenario 1 & 3 insiders
            if weekend:
                p_work = 0.45 if (bad and s in (1, 3)) else 0.04
                if rng.random() > p_work:
                    continue

            # Normal occasional overtime (creates realistic overlap / non-trivial boundary)
            benign_overtime = (not bad) and (rng.random() < 0.04)
            hin = rng.randint(7, 9)
            hout = rng.randint(17, 18) if not benign_overtime else rng.randint(19, 22)
            if bad and s == 1 and rng.random() < 0.80:
                hout = rng.randint(20, 23)
            if bad and s == 3 and rng.random() < 0.70:
                hin = rng.randint(6, 8)
                hout = rng.randint(19, 22)

            # Primary PC logon/logoff
            rec(logon, [eid(), ts(d, hin), u, pc_of[u], "Logon"], u, False)
            rec(logon, [eid(), ts(d, hout), u, pc_of[u], "Logoff"], u, bad and s == 1 and hout >= 20)

            # Lateral multi-PC logons (IT admins regularly touch extra PCs; other users occasionally use shared lab PCs)
            extra_pcs = 0
            if unit_of[u] == "IT_Administration" and rng.random() < 0.30:
                extra_pcs = rng.randint(1, 2)
            elif rng.random() < 0.03:
                extra_pcs = 1
            if bad and s == 3 and rng.random() < 0.75:
                extra_pcs = rng.randint(1, 3)
            for _ in range(extra_pcs):
                other_pc = rng.choice(all_pcs)
                lh = rng.randint(18, 22) if (bad and s == 3 and rng.random() < 0.65) else rng.randint(10, 16)
                rec(logon, [eid(), ts(d, lh), u, other_pc, "Logon"], u, bad and s == 3)
                rec(logon, [eid(), ts(d, min(23, lh + 1)), u, other_pc, "Logoff"], u, bad and s == 3)

            # Removable USB device activity
            if rng.random() < prof["usb_p"] or (benign_overtime and rng.random() < 0.25) or (bad and (
                (s == 1 and rng.random() < 0.72) or
                (s == 2 and rng.random() < 0.62) or
                (s == 3 and rng.random() < 0.70)
            )):
                n_usb = rng.randint(1, 3) if bad else (2 if rng.random() < 0.15 else 1)
                for _ in range(n_usb):
                    uh = rng.randint(18, 22) if (benign_overtime or (bad and s in (1, 3))) else rng.randint(9, 17)
                    rec(device, [eid(), ts(d, uh), u, pc_of[u], "Connect"], u, bad)
                    rec(device, [eid(), ts(d, uh), u, pc_of[u], "Disconnect"], u, bad)

            # File operations
            n_files = np.random.poisson(prof["files"])
            if bad and s == 2:
                n_files += rng.randint(4, 9)
            elif bad and s == 3:
                n_files += rng.randint(6, 12)
            for _ in range(n_files):
                if bad and s == 3 and rng.random() < 0.35:
                    ext = rng.choice(["exe", "zip", "bat"])
                elif bad and s in (1, 2) and rng.random() < 0.35:
                    ext = rng.choice(["zip", "pdf", "doc"])
                elif rng.random() < prof["exe_p"]:
                    ext = rng.choice(["exe", "dll"])
                else:
                    ext = rng.choice(["doc", "pdf", "txt", "xls", "ppt"])
                fh = rng.randint(18, max(18, hout)) if (bad and s in (1, 3) and rng.random() < 0.6) else rng.randint(hin, max(hin, hout))
                rec(file_, [eid(), ts(d, fh), u, pc_of[u], f"C:\\work\\f{rng.randint(0, 9999)}.{ext}", "x"], u, bad)

            # Email operations
            n_mails = np.random.poisson(prof["mails"])
            if bad and s == 2 and rng.random() < 0.65:
                n_mails += rng.randint(1, 4)
            for _ in range(n_mails):
                to = ";".join(f"{rng.choice(users).lower()}@dtaa.com" for _ in range(rng.randint(1, 3)))
                is_ext = rng.random() < prof["ext_mail_p"]
                bcc = "archive@external.com" if (is_ext and rng.random() < 0.06) else ""
                att = int(rng.random() < 0.18)
                sz = rng.randint(2_000, 75_000)
                mal_mail = False
                if bad and s == 2 and rng.random() < 0.35:
                    is_ext = True
                    if rng.random() < 0.45:
                        bcc = "personal_backup@gmail.com"
                    att = rng.randint(1, 2)
                    sz = rng.randint(90_000, 380_000)
                    mal_mail = True
                if is_ext:
                    to += ";partner@external.com"
                eh = rng.randint(hin, max(hin, hout))
                rec(email, [eid(), ts(d, eh), u, pc_of[u], to, "", bcc, f"{u.lower()}@dtaa.com", sz, att, "x"], u, mal_mail)

            # HTTP web browsing (includes realistic benign false-alarm triggers: security blogs, cloud docs, job browsing)
            n_http = np.random.poisson(prof["http"])
            for _ in range(n_http):
                r = rng.random()
                if r < 0.030:
                    site = rng.choice(job_sites)
                elif r < 0.055:
                    site = rng.choice(cloud_sites)
                elif r < 0.060 and unit_of[u] in ("IT_Administration", "Research_And_Engineering"):
                    site = "security-exploit-news.org/article"
                elif r < 0.062:
                    site = "wikileaks.org/news"
                else:
                    site = rng.choice(benign_sites)
                http.append([eid(), ts(d, rng.randint(hin, max(hin, hout))), u, pc_of[u], f"http://{site}/page", "x"])

            # Benign single-signal decoys (makes conjunctive AND-rules necessary, matching real CERT r4.2!)
            benign_job_seeker = (not bad) and (rng.random() < 0.035)   # job-hunting WITHOUT data theft
            benign_cloud_heavy = (not bad) and (not benign_overtime) and (rng.random() < 0.030)  # daytime cloud/news WITHOUT USB overtime

            if benign_job_seeker:
                for _ in range(rng.randint(3, 7)):
                    http.append([eid(), ts(d, rng.randint(hin, max(hin, hout))), u, pc_of[u],
                                 f"http://{rng.choice(job_sites)}/search", "x"])
            if benign_cloud_heavy:
                for _ in range(rng.randint(2, 4)):
                    site = "wikileaks.org/news" if rng.random() < 0.25 else rng.choice(cloud_sites) + "/sync"
                    http.append([eid(), ts(d, rng.randint(10, 16)), u, pc_of[u], f"http://{site}", "x"])

            if bad and s == 1 and rng.random() < 0.72:
                for _ in range(rng.randint(1, 2)):
                    site = "wikileaks.org/submit" if rng.random() < 0.45 else rng.choice(cloud_sites) + "/upload"
                    rec(http, [eid(), ts(d, max(18, hout - 1)), u, pc_of[u], f"http://{site}", "x"], u, True)
            elif bad and s == 2 and rng.random() < 0.75:
                for _ in range(rng.randint(3, 6)):
                    rec(http, [eid(), ts(d, rng.randint(hin, max(hin, hout))), u, pc_of[u],
                               f"http://{rng.choice(job_sites)}/apply", "x"], u, True)
            elif bad and s == 3 and rng.random() < 0.72:
                rec(http, [eid(), ts(d, rng.randint(hin, max(hin, hout))), u, pc_of[u],
                           "http://spy-keylog-hack.net/payload", "x"], u, True)

    H = lambda cols: ["id", "date", "user", "pc"] + cols
    pd.DataFrame(logon, columns=H(["activity"])).to_csv(f"{raw}/logon.csv", index=False)
    pd.DataFrame(device, columns=H(["activity"])).to_csv(f"{raw}/device.csv", index=False)
    pd.DataFrame(file_, columns=H(["filename", "content"])).to_csv(f"{raw}/file.csv", index=False)
    pd.DataFrame(email, columns=H(["to", "cc", "bcc", "from", "size", "attachments", "content"])).to_csv(f"{raw}/email.csv", index=False)
    pd.DataFrame(http, columns=H(["url", "content"])).to_csv(f"{raw}/http.csv", index=False)

    # Psychometric Big-5 (insiders in CERT r4.2 have slightly higher Neuroticism / lower Conscientiousness & Agreeableness)
    psy_rows = []
    for u in users:
        nb = neurotic_boost.get(u, 0)
        psy_rows.append(dict(
            employee_name=u, user_id=u,
            O=int(np.clip(np.random.normal(32, 7), 10, 50)),
            C=int(np.clip(np.random.normal(33 - 0.5 * nb, 7), 10, 50)),
            E=int(np.clip(np.random.normal(30, 7), 10, 50)),
            A=int(np.clip(np.random.normal(33 - 0.5 * nb, 7), 10, 50)),
            N=int(np.clip(np.random.normal(24 + nb, 7), 10, 50)),
        ))
    pd.DataFrame(psy_rows).to_csv(f"{raw}/psychometric.csv", index=False)

    pd.DataFrame({
        "employee_name": users,
        "user_id": users,
        "email": [u.lower() + "@dtaa.com" for u in users],
        "role": ["ITAdmin" if unit_of[u] == "IT_Administration" else "Employee" for u in users],
        "business_unit": 1,
        "functional_unit": [unit_of[u] for u in users],
        "department": [unit_of[u] for u in users],
        "team": "",
        "supervisor": "",
    }).to_csv(f"{raw}/LDAP/2010-01.csv", index=False)

    ans_rows = []
    for u, s in scen_of.items():
        os.makedirs(f"{ans}/r4.2-{s}", exist_ok=True)
        with open(f"{ans}/r4.2-{s}/r4.2-{s}-{u}.csv", "w", encoding="utf-8") as f:
            for r in mal[u]:
                f.write(",".join(["event"] + [str(x) for x in r[:5]]) + "\n")
        d0, dur = window_of[u]
        ans_rows.append(["4.2", s, f"r4.2-{s}-{u}.csv", u, ts(d0, 0, 0), ts(d0 + dur - 1, 23, 0)])
    pd.DataFrame(ans_rows, columns=["dataset", "scenario", "details", "user", "start", "end"]).to_csv(
        f"{ans}/insiders.csv", index=False
    )
    print(f"[OK] Generated CERT-r4.2-schema benchmark at {out}: {n_users} users, {n_days} days, "
          f"{len(scen_of)} insiders across 5/6 org units (Human_Resources = 0 insiders).")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/synthetic")
    ap.add_argument("--users", type=int, default=240)
    ap.add_argument("--days", type=int, default=120)
    a = ap.parse_args()
    main(a.out, a.users, a.days)
