"""Ephemeral experiment PKI. Provision separately from timed connections."""

import subprocess
from pathlib import Path

from src.security.base import SUITES

OPENSSL = Path("/opt/homebrew/opt/openssl@3/bin/openssl")


def generate(root, sites, profiles=SUITES):
    for sig in sorted({SUITES[s][2] for s in profiles} - {"none"}):
        folder = root / sig
        folder.mkdir(mode=0o700)

        def issue(*args, cwd=folder):
            subprocess.run([OPENSSL, *args], cwd=cwd, check=True, capture_output=True)

        key = {"mldsa65": ["ML-DSA-65"], "mldsa87": ["ML-DSA-87"]}.get(
            sig, ["ec", "-pkeyopt", "ec_paramgen_curve:prime256v1"]
        )
        for name in [
            "ca",
            "server",
            "other",
            *[f"client{i + 1}" for i in range(sites)],
        ]:
            ca = name == "ca"
            ext = (
                "basicConstraints=critical,CA:TRUE"
                if ca
                else "subjectAltName=DNS:" + name + ".local"
            )
            issue(
                "req",
                "-x509" if ca else "-new",
                "-newkey",
                *key,
                "-noenc",
                "-subj",
                "/CN=" + name + ".local",
                "-addext",
                ext,
                "-keyout",
                name + ".key",
                "-out",
                name + (".crt" if ca else ".csr"),
                *(["-days", "1"] if ca else []),
            )
            if not ca:
                issue(
                    "x509",
                    "-req",
                    "-in",
                    name + ".csr",
                    "-CA",
                    "ca.crt",
                    "-CAkey",
                    "ca.key",
                    "-CAcreateserial",
                    "-copy_extensions",
                    "copy",
                    "-days",
                    "1",
                    "-out",
                    name + ".crt",
                )
