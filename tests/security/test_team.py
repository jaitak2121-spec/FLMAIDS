import os
import socket
from concurrent.futures import ThreadPoolExecutor

import pytest

from src.security.identity import generate
from src.security.tls import Context


@pytest.mark.parametrize("reason", ["rotation", "expired"])
def test_real_psk(tmp_path, reason):
    generate(tmp_path, 1, ["H1"])
    a = Context(tmp_path, "H1", "server", resume=True)
    b = Context(tmp_path, "H1", "client1", resume=True)
    run = os.urandom(16)
    for seq in range(1, 5):
        if seq == 4 and reason == "expired":
            from src.security.tls import ffi, library

            ffi.cdef("long SSL_SESSION_set_time(SSL_SESSION*,long);", override=True)
            library().SSL_SESSION_set_time(b.ticket, 1)
        elif seq == 4:
            a = Context(tmp_path, "H1", "server", resume=True)
        with socket.socket() as sock, ThreadPoolExecutor(2) as pool:
            sock.bind(("127.0.0.1", 0))
            sock.listen()
            client = socket.create_connection(sock.getsockname())
            server, _ = sock.accept()
            jobs = [
                pool.submit(obj.open, c, run, 1, side, seq)
                for obj, c, side in [(a, server, True), (b, client, False)]
            ]
            if seq == 4:
                for j in jobs:
                    with pytest.raises(ConnectionError):
                        j.result()
                continue
            s, c = [j.result() for j in jobs]
            assert c.reused == s.reused == (seq > 1)
            s.send(b"model")
            assert c.receive() == b"model"
            c.send(b"update")
            assert s.receive() == b"update"
            c.close()
            s.close()


def test_service_identity_scope_and_alert():
    from src.team.service import Service

    g = Service()
    for identity in ("amy", "bob"):
        assert g.authorize(identity, "record", 1, 1, 1, b"ok") == (b"ok", False)
    with pytest.raises(PermissionError):
        g.authorize("amy", "unknown", 2, 2, 1, b"ok")
    with pytest.raises(PermissionError):
        g.authorize("amy", "record", 2, 2, 3, b"ok")
    assert g.authorize("amy", "record", 2, 2, 3, b"ok", True, 3, 0.56)[1]
    assert not g.authorize("amy", "record", 3, 3, 3, b"ok", False, 3, 0.5)[1]
    with pytest.raises(PermissionError):
        g.authorize("amy", "record", 4, 4, 3, b"ok", False, 3, 0.65)
    assert g.authorize("amy", "record", 4, 4, 4, b"ok")[0] is None
    assert "amy" not in g.sessions and "bob" in g.sessions and not g.proofs
    with pytest.raises(PermissionError):
        g.authorize("amy", "record", 5, 5, 1, b"ok")
    msg, tag = g.signed[0]
    assert g.verify(msg, tag) and not g.verify(msg + b"!", tag)
    g.reinstate("amy")
    with pytest.raises(PermissionError):
        g.authorize("amy", "record", 4, 5, 1, b"ok")
    assert g.authorize("amy", "record", 5, 5, 1, b"ok")[0] == b"ok"


def test_cooldown_expiry():
    from src.team.service import Service

    g = Service(ttl=2)
    g.authorize("bob", "record", 1, 1, 3, b"x", True, 3, 0.6)
    with pytest.raises(PermissionError):
        g.authorize("bob", "record", 2, 3, 3, b"x", False, 3, 0.5)


def test_duplicate_on_new_connection(tmp_path):
    from src.security.base import Stream

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        with (
            socket.create_connection(listener.getsockname()) as c,
            listener.accept()[0] as s,
        ):
            token = os.urandom(16)
            Stream(c, token, 1, False, 1).send(b"tree")
            with pytest.raises(ValueError):
                Stream(s, token, 1, True, 2).receive()
