"""Convert official raw CMU CERT r4.2 logs into a labelled user-day behavioral table.

Streams `http.csv` directly from `data/r4.2/http.csv` if present, OR zero-disk streams
`r4.2/http.csv` straight out of `data/archives/r4.2.tar.bz2` via `tar.exe -xOf` so all
28.4M HTTP records are processed without needing 15 GB of extra disk space.

Usage:
    .\.venv\Scripts\python.exe -m flmaids.preprocess
"""
import argparse
from collections import Counter, defaultdict
import glob
import os
import subprocess
import time

import numpy as np
import pandas as pd

from . import config as C

LOG_COLS = {
    "logon": ["id", "date", "user", "pc", "activity"],
    "device": ["id", "date", "user", "pc", "activity"],
    "file": ["id", "date", "user", "pc", "filename", "content"],
    "email": ["id", "date", "user", "pc", "to", "cc", "bcc", "from", "size", "attachments", "content"],
    "http": ["id", "date", "user", "pc", "url", "content"],
}

_WEEKEND_CACHE = {}


def _resolve_dir(base, marker):
    if os.path.exists(os.path.join(base, marker)):
        return base
    for sub in os.listdir(base) if os.path.isdir(base) else []:
        cand = os.path.join(base, sub)
        if os.path.isdir(cand) and os.path.exists(os.path.join(cand, marker)):
            return cand
    return base


def _has_header(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.readline().lower().startswith("id,")


def _read_chunks(path, name, usecols):
    cols = LOG_COLS[name]
    hdr = _has_header(path)
    return pd.read_csv(
        path,
        header=0 if hdr else None,
        names=None if hdr else cols,
        usecols=usecols,
        chunksize=C.CHUNKSIZE,
        dtype=str,
        on_bad_lines="skip",
        encoding="utf-8",
        encoding_errors="ignore",
    )


def _time_cols(df):
    """Ultra-fast vectorized parser for CERT fixed format 'MM/DD/YYYY HH:MM:SS'."""
    s = df["date"].dropna()
    valid = s.str.len() >= 16
    if not valid.all():
        df = df.loc[s.index[valid]].copy()
        s = df["date"]
    else:
        df = df.copy()

    day = s.str.slice(6, 10) + "-" + s.str.slice(0, 2) + "-" + s.str.slice(3, 5)
    hour = pd.to_numeric(s.str.slice(11, 13), errors="coerce").fillna(12).astype(np.int32)

    for uday in day.unique():
        if uday not in _WEEKEND_CACHE:
            ts = pd.to_datetime(uday, format="%Y-%m-%d", errors="coerce")
            _WEEKEND_CACHE[uday] = int(ts.dayofweek >= 5) if pd.notna(ts) else 0

    wknd = day.map(_WEEKEND_CACHE).values
    df["day"] = day.values
    df["hour"] = hour.values
    df["after"] = ((hour.values < C.WORK_START) | (hour.values >= C.WORK_END) | (wknd == 1)).astype(np.int32)
    return df


class Accumulator:
    """Accumulates per-(user, day) sums, min/max hours, unique PCs, and non-own-PC logons."""

    def __init__(self):
        self.parts = []
        self.minmax = []
        self.max_aggs = []
        self.pcs = defaultdict(set)
        self.user_pc_counts = defaultdict(Counter)

    def add(self, df):
        self.parts.append(df)

    def result(self):
        out = pd.concat(self.parts).groupby(["user", "day"]).sum()
        for mm in self.minmax:
            out = out.join(mm, how="outer")
        for mx in self.max_aggs:
            out = out.join(mx, how="outer")
        if self.pcs:
            primary_pc = {u: cnt.most_common(1)[0][0] for u, cnt in self.user_pc_counts.items() if cnt}
            n_pcs_s = pd.Series({k: len(v) for k, v in self.pcs.items()}, name="n_pcs")
            other_s = pd.Series(
                {(u, d): sum(1 for p in v if p != primary_pc.get(u)) for (u, d), v in self.pcs.items()},
                name="other_pc_n",
            )
            for s in (n_pcs_s, other_s):
                s.index = pd.MultiIndex.from_tuples(s.index, names=["user", "day"])
                out = out.join(s, how="outer")
        return out


def feat_logon(path, acc):
    mins, maxs = [], []
    for df in _read_chunks(path, "logon", ["date", "user", "pc", "activity"]):
        df = _time_cols(df)
        lg = df["activity"].str.lower().eq("logon").astype(np.int32)
        df = df.assign(logon_n=lg, logoff_n=1 - lg, logon_after=lg * df["after"])
        acc.add(df.groupby(["user", "day"])[["logon_n", "logoff_n", "logon_after"]].sum())
        mins.append(df[lg == 1].groupby(["user", "day"])["hour"].min())
        maxs.append(df[lg == 0].groupby(["user", "day"])["hour"].max())
        for u, d, p in zip(df["user"], df["day"], df["pc"]):
            acc.pcs[(u, d)].add(p)
            acc.user_pc_counts[u][p] += 1
    acc.minmax.append(pd.concat(mins).groupby(level=[0, 1]).min().rename("first_logon_hour"))
    acc.minmax.append(pd.concat(maxs).groupby(level=[0, 1]).max().rename("last_logoff_hour"))


def feat_device(path, acc):
    for df in _read_chunks(path, "device", ["date", "user", "activity"]):
        df = _time_cols(df)
        con = df["activity"].str.lower().eq("connect").astype(np.int32)
        df = df.assign(usb_connect=con, usb_disconnect=1 - con, usb_after=con * df["after"])
        acc.add(df.groupby(["user", "day"])[["usb_connect", "usb_disconnect", "usb_after"]].sum())


def feat_file(path, acc):
    for df in _read_chunks(path, "file", ["date", "user", "filename", "content"]):
        df = _time_cols(df)
        ext = df["filename"].str.extract(r"\.([A-Za-z0-9]+)$")[0].str.lower().fillna("")
        content_lc = df["content"].fillna("").str.lower()
        df = df.assign(
            file_n=1,
            file_after=df["after"],
            file_exe=ext.isin(["exe", "dll", "bat"]).astype(np.int32),
            file_doc=ext.isin(["doc", "docx", "pdf", "txt", "xls", "xlsx", "ppt"]).astype(np.int32),
            file_zip=ext.isin(["zip", "rar", "7z"]).astype(np.int32),
            file_keylog=content_lc.str.contains("keylog", regex=False).astype(np.int32),
        )
        cols = ["file_n", "file_after", "file_exe", "file_doc", "file_zip", "file_keylog"]
        acc.add(df.groupby(["user", "day"])[cols].sum())


def feat_email(path, acc):
    max_rcpts = []
    dom_pat = C.COMPANY_DOMAIN.lower()
    for i, df in enumerate(_read_chunks(path, "email", ["date", "user", "to", "cc", "bcc", "size", "attachments"])):
        df = _time_cols(df)
        rcpt = (df["to"].fillna("") + ";" + df["cc"].fillna("") + ";" + df["bcc"].fillna("")).str.lower()
        n_rcpt = rcpt.str.count("@")
        n_int = rcpt.str.count(dom_pat.replace(".", r"\."))
        att = pd.to_numeric(df["attachments"], errors="coerce").fillna(0)
        ext = (n_rcpt - n_int).clip(lower=0)
        df = df.assign(
            email_n=1,
            email_after=df["after"],
            email_rcpt=n_rcpt,
            email_ext_rcpt=ext,
            email_ext_any=(ext > 0).astype(np.int32),
            email_bcc=df["bcc"].notna().astype(np.int32),
            email_size=pd.to_numeric(df["size"], errors="coerce").fillna(0),
            email_att=att,
            email_ext_att=((ext > 0) & (att > 0)).astype(np.int32),
        )
        cols = [
            "email_n", "email_after", "email_rcpt", "email_ext_rcpt",
            "email_ext_any", "email_bcc", "email_size", "email_att", "email_ext_att",
        ]
        acc.add(df.groupby(["user", "day"])[cols].sum())
        max_rcpts.append(df.groupby(["user", "day"])["email_rcpt"].max())
        print(f"    email chunk {i + 1} processed", flush=True)
    if max_rcpts:
        acc.max_aggs.append(pd.concat(max_rcpts).groupby(level=[0, 1]).max().rename("email_max_rcpt"))


def _process_http_chunks(chunk_iter, acc):
    compiled = {
        k: "|".join(s.replace(".", r"\.") for s in kws)
        for k, kws in C.DOMAIN_KEYWORDS.items()
    }
    for i, df in enumerate(chunk_iter):
        t0 = time.time()
        df = _time_cols(df)
        # Extract only host domain: 'http://domain.com/path' -> 'domain.com'
        dom = df["url"].fillna("").str.split("/", n=3).str[2].fillna("").str.lower()
        new = {"http_n": 1, "http_after": df["after"]}
        for k, pat in compiled.items():
            new[k] = dom.str.contains(pat, regex=True).astype(np.int32)
        df = df.assign(**new)
        acc.add(df.groupby(["user", "day"])[list(new)].sum())
        print(f"    http chunk {i + 1:2d} ({len(df):,} rows) processed in {time.time() - t0:.1f}s", flush=True)


def feat_http(path, archive_path, acc):
    if os.path.exists(path):
        print(f"[+] http.csv (disk: {path})", flush=True)
        _process_http_chunks(_read_chunks(path, "http", ["date", "user", "url"]), acc)
    elif archive_path and os.path.exists(archive_path):
        print(f"[+] http.csv (zero-disk streaming from {archive_path})", flush=True)
        proc = subprocess.Popen(["tar.exe", "-xOf", str(archive_path), "r4.2/http.csv"], stdout=subprocess.PIPE)
        try:
            reader = pd.read_csv(
                proc.stdout,
                header=0,
                usecols=["date", "user", "url"],
                chunksize=C.CHUNKSIZE,
                dtype=str,
                on_bad_lines="skip",
                encoding="utf-8",
                encoding_errors="ignore",
            )
            _process_http_chunks(reader, acc)
        finally:
            proc.stdout.close()
            proc.wait()
    else:
        print("[!] http.csv not found on disk or archive - skipped", flush=True)


def load_ldap(raw):
    files = sorted(glob.glob(os.path.join(raw, "LDAP", "*.csv")))
    if not files:
        return pd.DataFrame(columns=["user", "org_unit", "is_it_admin"])
    ld = pd.concat([pd.read_csv(f, dtype=str) for f in files]).drop_duplicates("user_id", keep="first")
    unit = ld.get("functional_unit", ld.get("business_unit", pd.Series("unknown", index=ld.index)))
    role = ld.get("role", pd.Series("", index=ld.index)).fillna("")
    return pd.DataFrame({
        "user": ld["user_id"],
        "org_unit": unit.fillna("unknown"),
        "is_it_admin": role.str.lower().eq("itadmin").astype(np.int32),
    })


def load_labels(answers):
    """Return set of malicious (user, day) and user->scenario map for the 70 official r4.2 insiders."""
    mal, scen = set(), {}
    ins_path = os.path.join(answers, "insiders.csv")
    if os.path.exists(ins_path):
        ins = pd.read_csv(ins_path, dtype=str)
        ins = ins[ins["dataset"].astype(str).str.strip() == "4.2"]
        for _, r in ins.iterrows():
            scen[r["user"].strip()] = int(float(r["scenario"]))

    for f in glob.glob(os.path.join(answers, "r4.2-*", "*.csv")):
        # Derive true insider user_id from filename 'r4.2-3-BBS0039.csv' -> 'BBS0039'
        stem = os.path.splitext(os.path.basename(f))[0]
        owner_insider = stem.split("-")[-1]
        with open(f, "r", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                p = line.strip().split(",")
                if len(p) < 4:
                    continue
                u = p[3].strip()
                # Never mark an innocent supervisor reply/victim account as an insider;
                # only mark official r4.2 insider accounts from insiders.csv!
                if scen and u not in scen:
                    continue
                ts = pd.to_datetime(p[2], format=C.DATE_FMT, errors="coerce")
                if pd.notna(ts):
                    mal.add((u, ts.strftime("%Y-%m-%d")))
                    if u not in scen:
                        scen[u] = int(os.path.basename(os.path.dirname(f)).split("-")[-1])
                elif owner_insider in scen:
                    pass
    return mal, scen


def add_user_deviation_features(feats, window=C.ROLLING_WINDOW):
    """Per-user causal rolling z-score deviations using strictly past user history."""
    feats = feats.sort_values(["user", "day"]).reset_index(drop=True)
    behav_cols = [
        c for c in [
            "logon_after", "n_pcs", "other_pc_n", "usb_connect", "usb_after",
            "file_n", "file_after", "file_exe", "file_zip", "file_keylog",
            "email_ext_rcpt", "email_ext_att", "email_bcc", "email_max_rcpt", "email_size",
            "http_n", "http_after", "http_job", "http_competitor", "http_cloud", "http_leak", "http_hack",
        ]
        if c in feats.columns
    ]
    g = feats.groupby("user", sort=False)
    dev_dict = {}
    for col in behav_cols:
        past = g[col].shift(1)
        rmean = past.groupby(feats["user"], sort=False).transform(
            lambda s: s.rolling(window, min_periods=3).mean()
        )
        rstd = past.groupby(feats["user"], sort=False).transform(
            lambda s: s.rolling(window, min_periods=3).std()
        )
        dev_dict[f"dev_{col}"] = ((feats[col] - rmean.fillna(feats[col])) / (rstd.fillna(0.0) + 1.0)).astype(np.float32)
    return pd.concat([feats, pd.DataFrame(dev_dict, index=feats.index)], axis=1)


def build(raw, answers, out, archive_path=str(C.ARCHIVE_R42)):
    t_start = time.time()
    raw = _resolve_dir(raw, "logon.csv")
    answers = _resolve_dir(answers, "insiders.csv")
    acc = Accumulator()

    for name, fn in [("logon", feat_logon), ("device", feat_device), ("file", feat_file), ("email", feat_email)]:
        p = os.path.join(raw, f"{name}.csv")
        if os.path.exists(p):
            print(f"[+] {name}.csv", flush=True)
            fn(p, acc)
        else:
            print(f"[!] missing {p} - skipped", flush=True)

    feat_http(os.path.join(raw, "http.csv"), archive_path, acc)

    print("[+] Joining user-day table, psychometric scores, LDAP org units, and 14-day rolling deviations...", flush=True)
    feats = acc.result().fillna(0).reset_index()

    psy_p = os.path.join(raw, "psychometric.csv")
    if os.path.exists(psy_p):
        psy = pd.read_csv(psy_p).rename(columns={"user_id": "user"})[["user", "O", "C", "E", "A", "N"]]
        feats = feats.merge(psy, on="user", how="left")

    feats = feats.merge(load_ldap(raw), on="user", how="left")
    feats["org_unit"] = feats["org_unit"].fillna("unknown")
    feats["is_it_admin"] = feats.get("is_it_admin", 0).fillna(0).astype(int)
    feats["is_weekend"] = (pd.to_datetime(feats["day"]).dt.dayofweek >= 5).astype(int)
    feats = add_user_deviation_features(feats)

    mal, scen = load_labels(answers)
    feats["label"] = [int((u, d) in mal) for u, d in zip(feats["user"], feats["day"])]
    feats["scenario"] = [scen.get(u, 0) if l else 0 for u, l in zip(feats["user"], feats["label"])]
    feats = feats.fillna(0)

    os.makedirs(os.path.dirname(out), exist_ok=True)
    feats.to_csv(out, index=False, float_format="%.4f", compression="infer")
    ins_users = feats.loc[feats["label"] == 1, "user"].nunique()
    print(f"[OK] Real CERT r4.2 feature table built in {time.time() - t_start:.1f}s:\n"
          f"     {len(feats):,} user-days | {feats['label'].sum():,} malicious user-days | "
          f"{feats['user'].nunique():,} total users ({ins_users} insiders) | "
          f"{feats['org_unit'].nunique()} LDAP org units -> {out}", flush=True)
    return feats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(C.RAW_DIR))
    ap.add_argument("--answers", default=str(C.ANSWERS_DIR))
    ap.add_argument("--archive", default=str(C.ARCHIVE_R42))
    ap.add_argument("--out", default=str(C.FEATURES_CSV))
    a = ap.parse_args()
    build(a.raw, a.answers, a.out, a.archive)
