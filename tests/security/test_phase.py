from hashlib import sha256

import numpy as np
import pytest
from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives.asymmetric import mldsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305

from src.security.access import Gate, decision, tier, update
from src.security.base import HEADER
from src.security.experiment import policy
from src.security.identity import SUITES, generate
from src.security.policy import trace
from src.security.smoke import Context, pair


@pytest.fixture(scope="module")
def keys(tmp_path_factory):
    root = tmp_path_factory.mktemp("tls")
    generate(root, 1)
    return root


@pytest.mark.parametrize("name", SUITES)
def test_negotiation_and_recovery(keys, name):
    a, b = pair(Context(keys, name, "server"), Context(keys, name, "client1"))
    try:
        for i in (0, 10, 35000):
            a.send(bytes(i))
            assert b.receive() == bytes(i)
            b.send(b"update")
            assert a.receive() == b"update"
        assert hasattr(a, "handshake") == (name != "S0")
    finally:
        a.close()
        b.close()
    assert a.count == b.count


@pytest.mark.parametrize(
    "left,right", [("S2", "S1"), ("S6", "S2"), ("S4", "S5"), ("S4", "H1")]
)
def test_no_downgrade(keys, left, right):
    with pytest.raises(ConnectionError):
        pair(Context(keys, left, "server"), Context(keys, right, "client1"))


@pytest.mark.parametrize("name", ["S1", "S4", "S5", "S6", "H1", "H2"])
def test_wrong_identity(keys, name):
    with pytest.raises(ConnectionError):
        pair(Context(keys, name, "server"), Context(keys, name, "other"))


def test_untrusted_ca(keys, tmp_path):
    generate(tmp_path, 1, ["S2"])
    with pytest.raises(ConnectionError):
        pair(Context(keys, "S2", "server"), Context(tmp_path, "S2", "client1"))


@pytest.mark.parametrize("field", ["sequence", "run", "site", "direction", "digest"])
def test_reject_frame(keys, field):
    a, b = pair(Context(keys, "S4", "server"), Context(keys, "S4", "client1"))
    try:
        b.send(b"u")
        assert a.receive() == b"u"
        h = {
            "run": a.run,
            "sequence": 2,
            "site": 1,
            "direction": 0,
            "size": 1,
            "digest": sha256(b"u").digest(),
        }
        h[field] = {
            "sequence": 1,
            "run": b"x" * 16,
            "site": 2,
            "direction": 1,
            "digest": bytes(32),
        }[field]
        b.write(HEADER.pack(*h.values()) + b"u")
        with pytest.raises(ValueError):
            a.receive()
    finally:
        a.close()
        b.close()


@pytest.mark.parametrize("alg,n", [(AESGCM, 16), (AESGCM, 32), (ChaCha20Poly1305, 32)])
def test_modified_and_wrong_key(alg, n):
    c = alg(bytes(n))
    nonce = bytes(12)
    msg = c.encrypt(nonce, b"update", b"context")
    with pytest.raises(InvalidTag):
        c.decrypt(nonce, msg[:-1] + bytes([msg[-1] ^ 1]), b"context")
    with pytest.raises(InvalidTag):
        alg(b"x" * n).decrypt(nonce, msg, b"context")


@pytest.mark.parametrize("factory", [mldsa.MLDSA65PrivateKey, mldsa.MLDSA87PrivateKey])
def test_signature(factory):
    k = factory.generate()
    sig = k.sign(b"payload")
    with pytest.raises(InvalidSignature):
        k.public_key().verify(sig, b"invalid")
    with pytest.raises(InvalidSignature):
        factory.generate().public_key().verify(sig, b"payload")


def test_risk_and_boundaries():
    assert [tier(x) for x in (0, 0.1999, 0.2, 0.4499, 0.45, 0.6999, 0.7, 1)] == [
        1,
        1,
        2,
        2,
        3,
        3,
        4,
        4,
    ]
    assert decision(0.1, (0, True, 0, 0)) == 4
    assert decision(0.1, (2, False, 0, 0)) == 3
    with pytest.raises(ValueError):
        tier(np.nan)
    x = trace([1, 1, 2, 1], [1, 0, 0, 0.4], 0.5, 0.25)
    np.testing.assert_allclose(x[:3], [1, 0.75, 0])
    np.testing.assert_array_equal(x[:2], trace([1, 1], [1, 0], 0.5, 0.25))
    assert update(0.5, 0.5, None, 0.25)[0] == 0.7


def test_step_up_grants():
    g = Gate()
    assert g.request(1, "a", 1, 1, 3, b"demo") is None
    g.mock_approval(1, "b", 2, 1)
    assert g.request(1, "a", 2, 1, 3, b"demo") is None
    g.mock_approval(1, "a", 3, 1)
    assert g.request(1, "a", 3, 2, 3, b"demo") is None
    g.mock_approval(1, "a", 4, 2)
    assert g.request(1, "a", 4, 2, 3, b"demo") == b"demo"
    with pytest.raises(PermissionError):
        g.request(1, "a", 4, 2, 3, b"demo")


def test_session_lifecycle():
    g = Gate(ttl=2)

    def call(i, level=1):
        return g.request(1, "demo", i, i, level, b"demo")

    assert call(1) == b"demo"
    first = g.sessions[1]
    assert call(2, 2) == b"demo" and g.monitored == 1
    assert call(3) == b"demo" and first != g.sessions[1]
    assert call(4, 4) is None and 1 not in g.sessions and len(g.alerts) == 1
    assert call(5) is None
    g.reinstate(1)
    assert call(6) == b"demo" and first != g.sessions[1]
    with pytest.raises(PermissionError):
        call(6)


def test_nonce_uniqueness():
    seen = []

    class Recorder:
        def encrypt(self, nonce, data, aad):
            seen.append(nonce)
            return data

        def decrypt(self, nonce, data, aad):
            return data

    g = Gate()
    g.sessions[1] = (100, Recorder(), bytes(32))
    for i in range(80):
        g.request(1, "demo", i, i, 1, b"data")
    assert len(set(seen)) == 80


def test_policy_selection():
    assert policy(
        "HA", [{"positive": 0, "days": 100}, {"positive": 1, "days": 100}]
    ) == ["H1", "H2"]
    with pytest.raises(ValueError):
        policy("unknown", [])
