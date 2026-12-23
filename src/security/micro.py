"""Component timings. No custom handshake or protocol."""

import os
import random
import tempfile
import time
from pathlib import Path

import pandas as pd
import psutil
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, mldsa, mlkem, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from pqcrypto.kem import hqc_192

from src.security import hashsig
from src.security.base import HEADER
from src.security.identity import SUITES, generate
from src.security.smoke import pair
from src.security.tls import Context

PUB = Path("docs/security")
PRIVATE = Path("results/security")
proc = psutil.Process()


def bench(method, trial, data=b""):
    result = {"method": method, "trial": trial, "payload_bytes": len(data) or None}

    def measure(label, func, *args):
        start = time.perf_counter_ns()
        value = func(*args)
        result[label + "_us"] = (time.perf_counter_ns() - start) / 1000
        return value

    start = time.process_time_ns()
    if method.startswith("ML-KEM"):
        factory = (
            mlkem.MLKEM768PrivateKey
            if method.endswith("768")
            else mlkem.MLKEM1024PrivateKey
        )
        k = measure("keygen", factory.generate)
        p = k.public_key()
        result["public_bytes"] = len(p.public_bytes_raw())
        secret, ct = measure("encap", p.encapsulate)
        assert secret == measure("decap", k.decapsulate, ct)
        result["kem_bytes"] = len(ct)
    elif method == "HQC-192":
        pk, sk = measure("keygen", hqc_192.generate_keypair)
        ct, secret = measure("encap", hqc_192.encrypt, pk)
        assert secret == measure("decap", hqc_192.decrypt, sk, ct)
        result.update(public_bytes=len(pk), kem_bytes=len(ct))
    elif method == "X25519":
        k = measure("keygen", x25519.X25519PrivateKey.generate)
        other = x25519.X25519PrivateKey.generate()
        result["public_bytes"] = len(k.public_key().public_bytes_raw())
        assert measure("exchange", k.exchange, other.public_key()) == other.exchange(
            k.public_key()
        )
    elif method.startswith(("ML-DSA", "ECDSA", "SLH")):
        if method.startswith("SLH"):
            k = measure("keygen", hashsig.generate)
            p, result["public_bytes"] = hashsig.public(k)
            sig = measure("sign", hashsig.sign, k, data)
            measure("verify", hashsig.verify, p, sig, data)
        else:
            if method == "ECDSA-P256":
                k = measure("keygen", ec.generate_private_key, ec.SECP256R1())
                args = [ec.ECDSA(hashes.SHA256())]
                result["public_bytes"] = len(
                    k.public_key().public_bytes(
                        serialization.Encoding.X962,
                        serialization.PublicFormat.UncompressedPoint,
                    )
                )
            else:
                factory = (
                    mldsa.MLDSA65PrivateKey
                    if method.endswith("65")
                    else mldsa.MLDSA87PrivateKey
                )
                k = measure("keygen", factory.generate)
                args = []
                result["public_bytes"] = len(k.public_key().public_bytes_raw())
            p = k.public_key()
            sig = measure("sign", k.sign, data, *args)
            measure("verify", p.verify, sig, data, *args)
        result["signature_bytes"] = len(sig)
        try:
            if method.startswith("SLH"):
                hashsig.verify(p, sig, data + b"x")
            else:
                p.verify(sig, data + b"x", *args)
        except (ValueError, InvalidSignature):
            pass
        else:
            raise AssertionError("Invalid signature accepted")
    else:
        cipher = ChaCha20Poly1305 if method.startswith("ChaCha") else AESGCM
        key = measure("keygen", os.urandom, 16 if method.startswith("AES-128") else 32)
        c = cipher(key)
        nonce = os.urandom(12)
        ct = measure("encrypt", c.encrypt, nonce, data, b"update")
        assert data == measure("decrypt", c.decrypt, nonce, ct, b"update")
        result["encrypted_bytes"] = len(nonce) + len(ct)
    result.update(
        cpu_us=(time.process_time_ns() - start) / 1000,
        rss_mb=proc.memory_info().rss / 1e6,
    )
    return result


def main():
    payloads = [(PRIVATE / f"update{i}.bin").read_bytes() for i in [1, 8, 16, 24]]
    methods = [
        "AES-128-GCM",
        "AES-256-GCM",
        "ChaCha20-Poly1305",
        "ECDSA-P256",
        "ML-DSA-65",
        "ML-DSA-87",
        "SLH-DSA-SHA2-192f",
    ]
    rows = []
    jobs = [(m, d) for m in methods for d in payloads] + [
        (m, b"") for m in ["ML-KEM-768", "ML-KEM-1024", "X25519", "HQC-192"]
    ]
    for i in range(31):
        random.Random(i).shuffle(jobs)
        for m, d in jobs:
            row = bench(m, i, d)
            if i:
                rows.append(row)
    pd.DataFrame(rows).to_csv(PUB / "micro.csv", index=False)
    rows = []
    with tempfile.TemporaryDirectory() as root:
        folder = Path(root)
        generate(folder, 1)
        contexts = {
            m: (Context(folder, m, "server"), Context(folder, m, "client1"))
            for m in SUITES
        }
        for i in range(31):
            order = list(contexts)
            random.Random(i).shuffle(order)
            for m in order:
                a, b = pair(*contexts[m])
                timing = getattr(a, "handshake", None)
                for data in payloads:
                    t = time.perf_counter_ns()
                    a.send(data)
                    assert b.receive() == data
                    b.send(data)
                    assert a.receive() == data
                    elapsed = (time.perf_counter_ns() - t) / 1000
                    if i:
                        rows.append(
                            {
                                "profile": m,
                                "trial": i,
                                "payload_bytes": len(data),
                                "echo_us": elapsed,
                                "handshake_us": timing * 1e6 if timing else None,
                            }
                        )
                a.close()
                b.close()
                if i:
                    for row in rows[-len(payloads) :]:
                        row["session_bytes"] = a.count
                        row["overhead_bytes"] = a.count - 2 * sum(
                            len(d) + HEADER.size for d in payloads
                        )
    pd.DataFrame(rows).to_csv(PUB / "echo.csv", index=False)


if __name__ == "__main__":
    main()
