"""Bounded, ordered application frames. S0 is for local comparison only."""

import json
import struct
from hashlib import sha256
from pathlib import Path

SUITES = json.loads(Path("configs/security/suites.json").read_text())
HEADER = struct.Struct("!16sIBBI32s")
LIMIT = 8 * 1024 * 1024


class Stream:
    def __init__(self, sock, run, site, server, start=1):
        if sock.getpeername()[0] != "127.0.0.1":
            raise ValueError("Loopback only")
        self.sock = sock
        self.run = run
        self.site = site
        self.server = server
        self.sent = self.received = start
        self.count = 0

    def write(self, data):
        self.sock.sendall(data)
        self.count += len(data)

    def read(self, n):
        data = self.sock.recv(n)
        self.count += len(data)
        return data

    def exact(self, n):
        data = bytearray()
        while len(data) < n:
            chunk = self.read(n - len(data))
            if not chunk:
                raise EOFError("truncated message")
            data.extend(chunk)
        return bytes(data)

    def send(self, data):
        if len(data) > LIMIT:
            raise ValueError("frame too large")
        self.write(
            HEADER.pack(
                self.run,
                self.sent,
                self.site,
                self.server,
                len(data),
                sha256(data).digest(),
            )
            + data
        )
        self.sent += 1

    def receive(self):
        run, seq, site, direction, n, digest = HEADER.unpack(self.exact(HEADER.size))
        if (run, seq, site, direction) != (
            self.run,
            self.received,
            self.site,
            int(not self.server),
        ) or n > LIMIT:
            raise ValueError("Unexpected run, round, site, direction or length")
        data = self.exact(n)
        if sha256(data).digest() != digest:
            raise ValueError("transfer mismatch")
        self.received += 1
        return data

    def close(self):
        self.sock.close()
