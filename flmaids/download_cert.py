"""Automated Downloader for Official CMU CERT r4.2 Dataset & Ground-Truth Answers.

Why browser clicks on KiltHub sometimes fail:
  1. Built-in IDE browser tabs block multi-redirect S3 file downloads.
  2. KiltHub/Figshare uses temporary AWS S3 signed redirect URLs.

This script bypasses browser issues completely using two official public APIs:
  Source A (Fastest - Pre-extracted CSVs): Hugging Face mirror `nguynn/cert-insider-threat-datasets`
  Source B (Fallback - Official Archives): CMU KiltHub Figshare API (`articles/12841247/files`)

By default, it skips the 14 GB `http.csv` file (`--skip-http` default True) so all 1,000 real users,
70 insiders, LDAP org units, psychometric scores, logon, USB device, file, and email logs (~1.3 GB)
download in a couple of minutes. Pass `--include-http` to also download the 14 GB `http.csv`.

Usage:
    .\.venv\Scripts\python.exe -m flmaids.download_cert
    .\.venv\Scripts\python.exe -m flmaids.download_cert --include-http
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from flmaids import config as C

HF_REPO = "nguynn/cert-insider-threat-datasets"
HF_TREE_URL = f"https://huggingface.co/api/datasets/{HF_REPO}/tree/main?recursive=true"
HF_RESOLVE = f"https://huggingface.co/datasets/{HF_REPO}/resolve/main"
FIGSHARE_API = "https://api.figshare.com/v2/articles/12841247/files"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FLMAIDS-Research/1.0"}


def _get_json(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_file(url, dest: Path, expected_size=0):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and expected_size > 0 and dest.stat().st_size == expected_size:
        print(f"  [skip] {dest.name} already downloaded ({expected_size / 1e6:.1f} MB)")
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as out:
        total = int(resp.headers.get("Content-Length", expected_size or 0))
        done = 0
        last_pct = -10
        while True:
            chunk = resp.read(1024 * 1024)  # 1 MB chunks
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            if total > 0:
                pct = int(100 * done / total)
                if pct >= last_pct + 10:
                    print(f"    {dest.name}: {done / 1e6:.1f} / {total / 1e6:.1f} MB ({pct}%)", flush=True)
                    last_pct = pct
    os.replace(tmp, dest)
    print(f"  [OK] {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)", flush=True)


def try_huggingface(raw_dir: Path, ans_dir: Path, include_http: bool) -> bool:
    print(f"[1/2] Checking Hugging Face pre-extracted CERT r4.2 mirror ({HF_REPO})...", flush=True)
    items = _get_json(HF_TREE_URL)
    files = [x for x in items if x.get("type") == "file"]

    r42_csvs, ans_files = [], []
    for f in files:
        p = f["path"]
        pl = p.lower()
        size = int(f.get("size") or f.get("lfs", {}).get("size") or 0)
        if "answers/" in pl:
            if pl.endswith("insiders.csv") or ("r4.2" in pl and pl.endswith(".csv")):
                ans_files.append((p, size))
        elif ("/r4.2/" in pl or pl.startswith("r4.2/") or "cert_r4.2/" in pl) and pl.endswith(".csv"):
            if not include_http and pl.endswith("/http.csv"):
                print(f"  [info] Skipping {p} ({size / 1e9:.2f} GB) for fast mode (use --include-http for full web log)")
                continue
            r42_csvs.append((p, size))

    if not r42_csvs or not ans_files:
        return False

    print(f"  Found {len(r42_csvs)} CERT r4.2 CSV files and {len(ans_files)} answer files on Hugging Face!")
    for p, sz in ans_files:
        # Preserve relative structure under answers/ (e.g., insiders.csv, r4.2-1/*.csv)
        rel = p.split("answers/", 1)[-1]
        _download_file(f"{HF_RESOLVE}/{urllib.request.quote(p)}", ans_dir / rel, sz)

    for p, sz in r42_csvs:
        # Preserve relative structure under r4.2/ (e.g., logon.csv, LDAP/2010-01.csv)
        for token in ("r4.2/", "cert_r4.2/"):
            if token in p:
                rel = p.split(token, 1)[-1]
                break
        else:
            rel = Path(p).name
        _download_file(f"{HF_RESOLVE}/{urllib.request.quote(p)}", raw_dir / rel, sz)

    return True


def try_figshare(data_dir: Path, include_http: bool) -> bool:
    print(f"[Fallback] Querying official CMU KiltHub / Figshare API ({FIGSHARE_API})...", flush=True)
    files = _get_json(FIGSHARE_API)
    by_name = {f["name"]: f for f in files}
    if "r4.2.tar.bz2" not in by_name or "answers.tar.bz2" not in by_name:
        return False

    archives_dir = data_dir / "archives"
    ans_arc = archives_dir / "answers.tar.bz2"
    r42_arc = archives_dir / "r4.2.tar.bz2"

    print("  Downloading answers.tar.bz2 from CMU KiltHub...")
    _download_file(by_name["answers.tar.bz2"]["download_url"], ans_arc, int(by_name["answers.tar.bz2"]["size"]))

    print("  Downloading r4.2.tar.bz2 from CMU KiltHub (~1.5 GB compressed)...")
    _download_file(by_name["r4.2.tar.bz2"]["download_url"], r42_arc, int(by_name["r4.2.tar.bz2"]["size"]))

    ans_out = data_dir / "answers"
    ans_out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar.exe", "-xjf", str(ans_arc), "-C", str(ans_out)], check=True)

    cmd = ["tar.exe", "-xjf", str(r42_arc)]
    if not include_http:
        cmd += ["--exclude=*http.csv"]
    cmd += ["-C", str(data_dir)]
    print("  Extracting r4.2.tar.bz2 with built-in Windows tar.exe...", flush=True)
    subprocess.run(cmd, check=True)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(C.DATA_DIR))
    ap.add_argument("--include-http", action="store_true", help="Also download/extract the 14 GB http.csv")
    args = ap.parse_args()

    data_dir = Path(args.data_dir)
    raw_dir = data_dir / "r4.2"
    ans_dir = data_dir / "answers"

    ok = False
    try:
        ok = try_huggingface(raw_dir, ans_dir, args.include_http)
    except Exception as e:
        print(f"  [!] Hugging Face mirror error: {e}")

    if not ok:
        ok = try_figshare(data_dir, args.include_http)

    if not ok:
        print("[ERROR] Could not fetch CERT r4.2 from either source.", file=sys.stderr)
        sys.exit(1)

    print(f"\n[SUCCESS] Real CMU CERT r4.2 downloaded to:\n  Raw logs: {raw_dir}\n  Answers:  {ans_dir}")


if __name__ == "__main__":
    main()
