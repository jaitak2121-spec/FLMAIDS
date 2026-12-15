"""Candidate CERT day-end features. Only aggregate diagnostics leave data/."""

import csv
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

import indexed_bzip2
import pandas as pd

from src.preprocessing.scan import verify

SOURCES = ("file", "http", "device", "logon", "email")
FEATURES = [
    *SOURCES,
    *(s + "_offhours" for s in SOURCES),
    "Logon",
    "Logoff",
    "Connect",
    "Disconnect",
    "mail_bytes",
    "attachments",
]
KEY = Path("data/raw/answers.tar.bz2")


def rows(tar, item):
    return csv.reader(line.decode("latin1") for line in tar.extractfile(item))


def key_events():
    verify(KEY, "c0c96eaa06915e417504f932756f58d8")
    events = {}
    with tarfile.open(KEY) as tar:
        master = list(rows(tar, "answers/insiders.csv"))
        for release, scenario, details, owner, *_ in master[1:]:
            if release != "4.2":
                continue
            for source, event, stamp, actor, *_ in rows(
                tar, f"answers/r4.2-{scenario}/{details}"
            ):
                if event in events:
                    raise ValueError("Duplicate event in answer key")
                events[event] = (source, stamp, actor, owner, int(scenario))
    if len(events) != 7323:
        raise ValueError("Unexpected r4.2 answer coverage")
    return events


def add_activity(counts, source, row):
    stamp = row[1]
    counts[source] += 1
    if not "07" <= stamp[11:13] < "19":
        counts[source + "_offhours"] += 1
    if source in ("logon", "device"):
        counts[row[4]] += 1
    if source == "email":
        counts["mail_bytes"] += int(row[8])
        counts["attachments"] += int(row[9])


def extract(path):
    verify(path, "cf64caa378acb77cd0c608a5576d998c")
    answers = key_events()
    daily = defaultdict(lambda: dict.fromkeys(FEATURES, 0))
    labels = {}
    departments = {}
    skipped = 0
    total = 0
    with (
        indexed_bzip2.open(path, parallelization=5) as stream,
        tarfile.open(fileobj=stream, mode="r|", bufsize=2**20) as tar,
    ):
        for item in tar:
            name = Path(item.name).stem
            if item.name == "r4.2/LDAP/2009-12.csv":
                reader = rows(tar, item)
                header = next(reader)
                departments = {
                    r[header.index("user_id")]: r[header.index("department")].strip()
                    or "UNKNOWN"
                    for r in reader
                }
            if name not in SOURCES:
                continue
            print(name, flush=True)
            reader = rows(tar, item)
            if next(reader)[:4] != ["id", "date", "user", "pc"]:
                raise ValueError("Bad schema")
            for row in reader:
                total += 1
                event, stamp, user = row[:3]
                key = (user, stamp[:10])
                add_activity(daily[key], name, row)
                if event in answers:
                    source, date, actor, owner, scenario = answers.pop(event)
                    if (source, date, actor) != (name, stamp, user):
                        raise ValueError("Answer event mismatch")
                    if actor != owner:
                        skipped += 1
                        continue
                    if labels.setdefault(key, scenario) != scenario:
                        raise ValueError("Multiple scenarios on one user-day")
    if answers or not departments or total != 32770222:
        raise ValueError(f"Incomplete scan, {len(answers)} unmatched")
    frame = pd.DataFrame.from_dict(daily, orient="index")
    frame["scenario"] = [labels.get(k, 0) for k in frame.index]
    frame["department"] = [departments.get(k[0], "UNKNOWN") for k in frame.index]
    frame.index = pd.MultiIndex.from_tuples(frame.index, names=["user", "date"])
    frame = frame.reset_index()
    frame["date"] = pd.to_datetime(frame.date, format="%m/%d/%Y")
    print("Cross-account observables excluded from positive labels", skipped)
    return frame.sort_values(["date", "user"]).reset_index(drop=True)


if __name__ == "__main__":
    frame = extract(sys.argv[1])
    print(frame.shape, frame.scenario.value_counts(), frame.department.nunique())
    Path("data/unified").mkdir(exist_ok=True)
    frame.to_parquet("data/unified/proposal.parquet", index=False)
