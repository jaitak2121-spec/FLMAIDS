import numpy as np
import pytest
from cryptography.exceptions import InvalidTag

from src.aee.channel import Channel, policy, request
from src.aee.study import BAG, CYCLE, fit_site
from src.models.train import tree
from src.unified.learning import boost
from src.unified.split import Shard, fingerprint


@pytest.mark.parametrize("tier", [1, 2, 3])
def test_authenticated_channel(tier):
    ch = Channel(tier, "uplink")
    packet = ch.seal(b"tree", b"step")
    assert b"tree" not in packet
    with pytest.raises(InvalidTag):
        ch.open(packet, b"wrong")
    with pytest.raises(InvalidTag):
        ch.open(packet[:-1] + bytes([packet[-1] ^ 1]), b"step")
    assert ch.open(packet, b"step") == b"tree"
    with pytest.raises(ValueError):
        ch.open(packet, b"step")
    ch.revoke()
    with pytest.raises(PermissionError):
        ch.seal(b"x", b"step")


def test_cutoffs_and_grant():
    assert [policy(p, 0.5) for p in (0, 0.05, 0.25, 0.5, 1)] == [1, 2, 3, 4, 4]
    with pytest.raises(ValueError):
        policy(float("nan"), 0.5)
    ch = Channel(1, "grant")
    packet = ch.seal(b"private", b"a")
    assert request(0.5, 0.5, b"private", b"a", ch) == (4, None)
    with pytest.raises(PermissionError):
        ch.open(packet, b"a")
    for p in (0, 0.05, 0.25):
        assert request(p, 0.5, b"ok", b"b")[1] == b"ok"


@pytest.mark.parametrize("method", [BAG, CYCLE])
def test_encrypted_update_matches_original(tmp_path, method):
    x = np.random.default_rng(17).normal(size=(200, 48)).astype("float32")
    y = (x[:, 1] > 0).astype("int32")
    path = tmp_path / "site.npz"
    np.savez(path, x=x, y=y)
    shard = Shard(1, path, fingerprint(path), len(y))
    cfg = {
        "method": method,
        "clients": 7,
        "rate": 0.4,
        "seed": 17,
        "weight": 5,
        "depth": 5,
    }
    down = Channel(2, "down")
    up = Channel(3, "up")
    for step in range(2):
        raw = b"" if step == 0 else boost(b"", x, y, dict(cfg, method=CYCLE))
        packet = down.seal(raw, b"fit")
        result = fit_site(1, shard, down, up, packet, b"fit", cfg, None)
        recovered = up.open(result[0], b"fit")
        assert recovered == boost(raw, x, y, cfg)
        assert tree(recovered).num_boosted_rounds() == (
            1 if method == BAG else step + 1
        )
    with pytest.raises(ValueError):
        fit_site(2, shard, down, up, down.seal(b"", b"fit"), b"fit", cfg, None)


def test_request_hmac():
    ch = Channel(3, "request")
    packet = ch.seal(bytes(4096), b"request-id")
    assert len(packet) == 4096 + 12 + 16 + 16 + 32
    with pytest.raises(InvalidTag):
        ch.open(packet[:-1] + bytes([packet[-1] ^ 1]), b"request-id")
    assert ch.open(packet, b"request-id") == bytes(4096)
