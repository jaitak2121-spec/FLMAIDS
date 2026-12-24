import os
import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from src.security.identity import SUITES, generate
from src.security.tls import Context


def pair(a, b, site=1):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        c = socket.create_connection(listener.getsockname())
        s, _ = listener.accept()
    run = os.urandom(16)
    with ThreadPoolExecutor(2) as pool:
        left = pool.submit(a.open, s, run, site, True)
        right = pool.submit(b.open, c, run, site, False)
        try:
            return left.result(), right.result()
        except Exception:
            c.close()
            s.close()
            raise


if __name__ == "__main__":
    with TemporaryDirectory() as d:
        root = Path(d)
        generate(root, 1)
        for name in SUITES:
            a, b = pair(Context(root, name, "server"), Context(root, name, "client1"))
            a.send(b"ping")
            assert b.receive() == b"ping"
            b.send(b"pong")
            assert a.receive() == b"pong"
            a.close()
            b.close()
            print(name, a.count, flush=True)
