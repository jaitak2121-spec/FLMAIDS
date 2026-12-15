"""Stream the original archive without writing raw records to disk."""

import csv
import hashlib
import json
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path

import indexed_bzip2


def verify(path, expected):
    with open(path, "rb") as stream:
        if hashlib.file_digest(stream, "md5").hexdigest() != expected:
            raise ValueError("Wrong release or incomplete download")


def scan(path, out):
    verify(path, "cf64caa378acb77cd0c608a5576d998c")
    features = defaultdict(Counter)
    audit = {}
    out.mkdir(exist_ok=True, parents=True)
    with (
        indexed_bzip2.open(path, parallelization=5) as stream,
        tarfile.open(fileobj=stream, mode="r|", bufsize=1024**2) as tar,
    ):
        for item in tar:
            if not item.isfile():
                continue
            print(item.name, item.size, flush=True)
            info = audit[item.name] = dict(bytes=item.size)
            if not item.name.lower().endswith(".csv"):
                if item.name.endswith(".txt"):
                    (out / Path(item.name).name).write_bytes(
                        tar.extractfile(item).read()
                    )
                continue
            name = Path(item.name).stem
            reader = csv.reader(line.decode("latin1") for line in tar.extractfile(item))
            cols = next(reader)
            info["columns"] = cols
            missing = [0] * len(cols)
            users = set()
            first, last = "9999", ""
            activity = name in {"file", "logon", "device", "email", "http"}
            u = (
                cols.index("user")
                if "user" in cols
                else cols.index("user_id")
                if "user_id" in cols
                else None
            )
            count = 0
            for row in reader:
                if not row:
                    continue
                count += 1
                if len(row) != len(cols):
                    info["irregular"] = info.get("irregular", 0) + 1
                if "" in row:
                    for j, v in enumerate(row[: len(cols)]):
                        if not v:
                            missing[j] += 1
                if u is None:
                    continue
                user = row[u]
                users.add(user)
                if not activity:
                    continue
                stamp = row[1]
                key = stamp[6:10] + stamp[:5] + stamp[11:]
                first = min(first, key)
                last = max(last, key)
                stats = features[user]
                stats[name] += 1
                if stamp[11:13] < "07" or stamp[11:13] >= "19":
                    stats[name + "_offhours"] += 1
                if name in ("device", "logon"):
                    stats[row[4]] += 1
                if name == "email":
                    stats["mail_bytes"] += int(row[8])
                    stats["attachments"] += int(row[9])
            info.update(
                rows=count, unique_users=len(users), empty=dict(zip(cols, missing))
            )
            if activity:
                info.update(first=first, last=last)
            (out / "audit.json").write_text(json.dumps(audit, indent=2))
            (out / "partial.json").write_text(json.dumps(features))
    (out / "features.json").write_text(json.dumps(features))
    (out / "audit.json").write_text(json.dumps(audit, indent=2))


if __name__ == "__main__":
    scan(sys.argv[1], Path("data/processed"))
