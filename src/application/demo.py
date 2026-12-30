"""Real loopback FL. Each worker owns one company and receives models over mutual TLS."""

import os
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np

from src.security.tls import Context
from src.workloads.transport import connect

# profile, tickets, socket lifetime (exchanges), adaptive employee encryption
MODES = {
    "classical": ("S2", True, 1, False),
    "lattice": ("S4", False, 1, False),
    "fresh": ("H1", False, 1, False),
    "psk": ("H1", True, 1, False),
    "adaptive": ("H1", True, 1, True),
    "persistent": ("H1", False, 0, False),
    "recovery": ("H1", True, 12, False),
}


class Link:
    def __init__(self, root, site, node, mode, pool):
        suite, self.resume, self.lifetime, _ = MODES[mode]
        self.ctx = (
            Context(root, suite, "server", resume=self.resume),
            Context(root, suite, f"client{site}", resume=self.resume),
        )
        self.node = node
        self.pool = pool
        self.site = site
        self.run = os.urandom(16)
        self.seq = 1
        self.s = None
        self.full = []
        self.reused = []
        self.wire = self.payload = self.write = self.read = 0
        self.log = sha256()
        self.delivered = []

    def client(self, args):
        raw = self.c.receive()
        if args is None:
            self.delivered.append(raw)
            reply = sha256(raw).digest()
        else:
            reply = self.node.learn(raw, *args)
        self.c.send(reply)
        return sha256(raw).digest(), sha256(reply).digest()

    def transfer(self, raw, args):
        if self.s is None:
            self.s, self.c = connect(
                self.pool,
                *self.ctx,
                self.run,
                self.site,
                self.seq,
                self.resume and self.seq > 1,
            )
            (self.reused if self.s.reused else self.full).append(
                1000 * max(self.s.handshake, self.c.handshake)
            )
        job = self.pool.submit(self.client, args)
        self.s.send(raw)
        reply = self.s.receive()
        received, sent = job.result()
        if (
            received != sha256(raw).digest()
            or sent != sha256(reply).digest()
            or (args is None and reply != received)
        ):
            raise ValueError("Delivery mismatch")
        self.log.update(received + sent)
        self.payload += len(raw) + len(reply)
        if self.lifetime and self.seq % self.lifetime == 0:
            self.close()
        self.seq += 1
        return reply

    def close(self):
        if self.s is not None:
            self.c.close()
            self.s.close()
            self.wire += self.s.count
            self.write += self.s.write_ns + self.c.write_ns
            self.read += self.s.read_ns + self.c.read_ns
            self.s = None

    def predict(self, window):
        pairs = [self.node.predict(raw, window) for raw in self.delivered]
        return pairs[0][0], np.mean([p for _, p in pairs], axis=0)


class Links:
    def __init__(self, root, nodes, mode, pool):
        self.sites = [Link(root, i + 1, n, mode, pool) for i, n in enumerate(nodes)]

    def exchange(self, i, raw, args):
        return self.sites[i].transfer(raw, args)

    def distribute(self, model):
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(lambda link: link.transfer(model, None), self.sites))

    def predict(self, window):
        return tuple(
            np.concatenate(xs)
            for xs in zip(*(s.predict(window) for s in self.sites), strict=True)
        )

    def stats(self):
        full = [ms for s in self.sites for ms in s.full]
        resumed = [ms for s in self.sites for ms in s.reused]
        return {
            "full": len(full),
            "resumed": len(resumed),
            "full_ms": np.mean(full),
            "resumed_ms": np.mean(resumed) if resumed else None,
            "write_cpu_ms": sum(s.write for s in self.sites) / 1e6,
            "read_cpu_ms": sum(s.read for s in self.sites) / 1e6,
            "wire_bytes": sum(s.wire for s in self.sites),
            "payload_bytes": sum(s.payload for s in self.sites),
            "transcript": sha256(
                b"".join(s.log.digest() for s in self.sites)
            ).hexdigest(),
        }
