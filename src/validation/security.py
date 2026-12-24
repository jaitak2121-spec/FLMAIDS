"""Ephemeral mTLS loopback and isolated primitive timings."""

import subprocess as sp
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import pandas as pd
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem

from src.validation.bench import BAG, CYC, PUB, WORK


def primitives(data):
    rows = []
    for i in range(31):
        row = {"trial": i}

        def measure(name, fn, *args, row=row):
            t = perf_counter_ns()
            result = fn(*args)
            row[name + "_us"] = (perf_counter_ns() - t) / 1000
            return result

        k = measure("kem_key", mlkem.MLKEM768PrivateKey.generate)
        shared, ct = measure("encapsulate", k.public_key().encapsulate)
        recovered = measure("decapsulate", k.decapsulate, ct)
        assert shared == recovered
        d = measure("dsa_key", mldsa.MLDSA65PrivateKey.generate)
        sig = measure("sign", d.sign, data)
        measure("verify", d.public_key().verify, sig, data)
        try:
            d.public_key().verify(sig, data + b"x")
        except InvalidSignature:
            pass
        else:
            raise AssertionError("changed message accepted")
        row.update(
            ciphertext_bytes=len(ct), signature_bytes=len(sig), model_bytes=len(data)
        )
        if i:
            rows.append(row)
    return pd.DataFrame(rows)


def credentials(folder):
    def run(*args):
        sp.run(
            ["/opt/homebrew/opt/openssl@3/bin/openssl", *args],
            cwd=folder,
            capture_output=True,
            check=True,
        )

    for role, name in zip(
        ["ca", "server", "client", "other"],
        ["ca", "server.local", "site.local", "wrong.local"],
    ):
        ca = role == "ca"
        run(
            "req",
            "-x509" if ca else "-new",
            "-newkey",
            "ec",
            "-pkeyopt",
            "ec_paramgen_curve:prime256v1",
            "-noenc",
            "-subj",
            "/CN=" + name,
            "-keyout",
            role + ".key",
            "-out",
            role + (".pem" if ca else ".csr"),
            *(
                ["-days", "1", "-addext", "basicConstraints=critical,CA:TRUE"]
                if ca
                else ["-addext", "subjectAltName=DNS:" + name]
            ),
        )
        if not ca:
            run(
                "x509",
                "-req",
                "-in",
                role + ".csr",
                "-CA",
                "ca.pem",
                "-CAkey",
                "ca.key",
                "-CAcreateserial",
                "-copy_extensions",
                "copy",
                "-days",
                "1",
                "-out",
                role + ".pem",
            )


def main():
    results = []
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        credentials(folder)
        for name in (BAG, CYC):
            data = (WORK / "primary/17-department-5" / (name + ".model")).read_bytes()
            (folder / "model.bin").write_bytes(data)
            if name == BAG:
                primitives(data).to_csv(PUB / "primitives.csv", index=False)
            for group in ("X25519", "X25519MLKEM768"):

                def call(role, group=group):
                    return sp.run(
                        [(WORK / "loopback").resolve(), group, role],
                        cwd=folder,
                        capture_output=True,
                        text=True,
                        timeout=30,
                        check=False,
                    )

                bad = call("other")
                assert bad.returncode and "certificate verify failed" in bad.stderr, (
                    bad.stderr
                )
                good = call("client")
                assert good.returncode == 0, good.stderr
                assert (folder / "echo.bin").read_bytes() == data
                frame = pd.read_csv(
                    StringIO(good.stdout),
                    names=[
                        "group",
                        "trial",
                        "handshake_us",
                        "echo_us",
                        "wire_bytes",
                        "model_bytes",
                    ],
                )
                assert len(frame) == 30
                frame["method"] = name
                frame["total_us"] = frame.handshake_us + frame.echo_us
                results.append(frame)
    pd.concat(results).to_csv(PUB / "tls.csv", index=False)


if __name__ == "__main__":
    main()
