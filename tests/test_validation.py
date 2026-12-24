from xml.etree import ElementTree

import numpy as np
import pandas as pd
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from PIL import Image

from src.validation.bench import FEATURES, PUB, metrics, prepare
from src.validation.eligibility import flags, proxy, release
from src.validation.security import primitives


def test_prefix_locality_and_history():
    d = pd.DataFrame(
        dict(
            user=["x", "y"] * 3,
            department=["a", "b"] * 3,
            scenario=[1, 0] * 3,
            date=pd.to_datetime(
                ["2010-01-01"] * 2 + ["2010-03-01"] * 2 + ["2010-12-01"] * 2
            ),
            **{k: np.arange(6) for k in FEATURES},
        )
    )
    shards, val, profile, _ = prepare(d, "department", 17, 2)
    assert sorted(v["positive"] for v in profile) == [0, 2]
    assert all(len(set(y)) == 1 for x, y in shards)
    assert proxy(d)[:4] == proxy(d.iloc[:4])
    d.loc[4:, FEATURES] = 1000
    other = prepare(d, "department", 17, 2)[0]
    for (x, y), (a, b) in zip(shards, other):
        np.testing.assert_array_equal(x, a)
    assert val[0].shape == (2, 48)


def test_alerts():
    s = np.array([0, 0, 1, 2, 3])
    m = metrics(s > 0, np.array([0.1, 0.7, 0.3, 0.5, 0.6]), 0.5, s)
    assert m["tp"] == 2 and m["fp"] == 1 and m["accuracy"] == 0.6
    assert m["recall1"] == 0 and m["recall2"] == 1


def test_policy():
    assert not flags(100, True, 4, 1)
    for state in [
        (0, True, 0, 0),
        (10, False, 0, 0),
        (100, True, 5, 0),
        (100, True, 0, 2),
        (10, None, 0, 0),
    ]:
        assert flags(*state)
    c = AESGCM(AESGCM.generate_key(bit_length=256))
    assert release(True, c, b"record", b"context") == (None, 0, 0)
    assert release(False, c, b"record", b"context")[0] == b"record"


def test_primitives():
    assert len(primitives(b"test message")) == 30


def test_summaries():
    r = pd.read_csv(PUB / "primary/runs.csv")
    assert len(r) == 50
    np.testing.assert_allclose(r.accuracy, (r.tp + r.tn) / 84029)
    assert (r.tp + r.fn == 244).all()
    assert len(pd.read_csv(PUB / "replay.csv")) == 130
    assert len(pd.read_csv(PUB / "tls.csv")) == 120
    imgs = list((PUB / "figures").glob("*.png"))
    assert len(imgs) >= 20
    for p in imgs:
        with Image.open(p) as pic:
            assert round(pic.info["dpi"][0]) == 300
            pic.verify()
        assert p.with_suffix(".pdf").read_bytes().startswith(b"%PDF")
        assert ElementTree.parse(p.with_suffix(".svg")).getroot().tag.endswith("svg")


def test_bridge():
    from src.validation.bridge import risk

    users = np.array(["a", "a", "b"])
    scores = np.array([0.8, 0.1, 0.2])
    r = risk(users, scores, 0.5)
    np.testing.assert_allclose(r[:2], risk(users[:2], scores[:2], 0.5))
    np.testing.assert_allclose(r[2], 0.28)
    d = pd.read_csv(PUB / "bridge.csv")
    assert (d.tp + d.fn == 197).all()
    assert (d.fp + d.tn == 65992).all()
    np.testing.assert_allclose(d.balanced, (d.recall + 1 - d.fpr) / 2)
    assert (pd.read_csv(PUB / "channel_control.csv").max_abs_score_change == 0).all()
