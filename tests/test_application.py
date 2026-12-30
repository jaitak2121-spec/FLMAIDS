from dataclasses import replace

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from src.application.recovery import DAY, SessionGate
from src.application.system import execute
from src.security.identity import generate
from src.security.base import HEADER
from src.security.smoke import Context, pair


@pytest.fixture
def setup():
    identity, admin = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()

    def sign(challenge):
        return (
            identity.sign(challenge.message("identity-and-mfa")),
            admin.sign(challenge.message("review-and-entitlement")),
        ), challenge.issued

    return identity.public_key(), admin.public_key(), sign


@pytest.mark.parametrize("adaptive", [True, False])
def test_session_lifecycle(setup, adaptive):
    identity, admin, approve = setup
    with pytest.raises(ValueError):
        SessionGate(identity, identity)
    gate = SessionGate(identity, admin, adaptive)
    assert gate.request("a", 0, 1) == 1
    original = gate.sessions["a"][1]
    assert gate.request("a", 1, 4, approve) == 4
    assert "a" not in gate.sessions
    assert gate.request("a", DAY, 1, approve) == 4
    assert gate.request("a", DAY + 1, 1) == 4
    assert gate.request("a", DAY + 2, 2, approve) == 4
    assert gate.request("a", DAY + 3, 3, approve) == 4
    assert gate.request("a", DAY + 4, 1, approve) == 1
    fresh = gate.sessions["a"][1]
    assert fresh is not original and gate.restored == 1
    if adaptive:
        assert fresh.master_secret != original.master_secret
    with pytest.raises(PermissionError):
        gate.request("a", DAY + 4, 1, approve)
    assert gate.request("a", 8 * DAY + 4, 2) == 2
    assert gate.sessions["a"][1] is not fresh
    assert gate.request("a", 9 * DAY, 3) == 3
    assert "a" not in gate.sessions


def test_scope_timeout_and_replay(setup):
    identity, admin, approve = setup
    gate = SessionGate(identity, admin)
    gate.request("a", 0, 4)

    def timeout(req):
        raise TimeoutError

    invalid = [
        timeout,
        lambda req: None,
        lambda req: ((b"", approve(req)[0][1]), req.issued),
        lambda req: ((approve(req)[0][0], b""), req.issued),
        lambda req: (approve(req)[0], req.issued + 300),
        lambda req: (approve(req)[0], req.issued - 1),
    ]
    for change in [
        {"user": "b"},
        {"resource": "other"},
        {"incident": 2},
        {"nonce": "other"},
    ]:
        invalid.append(lambda req, change=change: approve(replace(req, **change)))
    for j, callback in enumerate(invalid):
        assert gate.request("a", DAY + j, 1, callback) == 4
        assert "a" in gate.blocked and not gate.sessions
    replies = []

    def save(req):
        replies.append(approve(req))
        return replies[-1]

    assert gate.request("a", 2 * DAY, 1, save) == 1
    gate.request("a", 3 * DAY, 4)
    assert gate.request("a", 4 * DAY, 1, lambda req: (replies[0][0], req.issued)) == 4

    def superseded(req):
        gate.request("a", 5 * DAY + 1, 4)
        return approve(req)

    assert gate.request("a", 5 * DAY, 1, superseded) == 4
    assert gate.blocked["a"] == 5 * DAY + 1


def test_sustained():
    i, a = Ed25519PrivateKey.generate(), Ed25519PrivateKey.generate()
    g = SessionGate(i.public_key(), a.public_key(), sustained=True)

    def approve(r):
        return (
            i.sign(r.message("identity-and-mfa")),
            a.sign(r.message("review-and-entitlement")),
        ), r.issued

    assert g.request("a", 0, 4) == 4
    assert g.request("a", DAY, 1, approve) == 4
    assert g.request("a", 2 * DAY, 2, approve) == 4
    assert g.request("a", 3 * DAY, 1, approve) == 4
    assert g.request("a", 4 * DAY - 1, 1, approve) == 4
    assert g.request("a", 4 * DAY, 1) == 4
    assert (
        g.request("a", 4 * DAY + 1, 1, lambda r: (approve(r)[0], r.issued + 300)) == 4
    )
    assert g.request("a", 4 * DAY + 2, 1, approve) == 1
    assert g.restored == 1
    with pytest.raises(PermissionError):
        g.request("a", 4 * DAY + 2, 1, approve)


def test_hybrid_rejects_repeated_update(tmp_path):
    from hashlib import sha256

    from src.security.base import HEADER
    from src.security.identity import generate
    from src.security.smoke import Context, pair

    generate(tmp_path, 1, ["H1"])
    server, client = pair(
        Context(tmp_path, "H1", "server"), Context(tmp_path, "H1", "client1")
    )
    try:
        client.send(b"delta")
        assert server.receive() == b"delta"
        client.write(
            HEADER.pack(server.run, 1, 1, 0, 5, sha256(b"delta").digest()) + b"delta"
        )
        with pytest.raises(ValueError):
            server.receive()
    finally:
        client.close()
        server.close()


def test_hybrid_rejects_bad_frame(tmp_path):
    generate(tmp_path, 1, ["H1"])
    a, b = pair(Context(tmp_path, "H1", "server"), Context(tmp_path, "H1", "client1"))
    try:
        b.write(HEADER.pack(a.run, 1, 1, 0, 1, bytes(32)) + b"x")
        with pytest.raises(ValueError, match="transfer mismatch"):
            a.receive()
    finally:
        a.close()
        b.close()


def test_company_demo(tmp_path):
    generate(tmp_path, 5, ["H1"])
    result, replay = execute(tmp_path, "recovery", 17, "missing")
    sites = result["sites"]
    assert [s["site"] for s in sites] == ["Aster", "Birch", "Cobalt", "Drift", "Elm"]
    assert all(s["received"] == 2 for s in sites)
    assert sum(s["train"] for s in sites) == 91595
    assert sum(s["days"] for s in sites) == 22947
    assert sum(s["tp"] for s in sites) == 104
    assert sum(s["alert"] for s in sites) == 131
    assert len(result["history"]) == 48
    assert result["run"]["resumed"] > 0
    assert replay("missing")["decisions_digest"] == result["run"]["decisions_digest"]
