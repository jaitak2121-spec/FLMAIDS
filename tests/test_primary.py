"""Check the public six-model release without access to private data."""

import json
import re
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd
from PIL import Image

ROOT = Path("docs/daily/primary")


def test_public_results():
    df = pd.read_csv(ROOT / "seeds.csv")
    frozen = pd.read_csv(ROOT.parent / "runs.csv")
    keys = ["method", "mode", "seed"]
    assert len(df) == 30
    pd.testing.assert_frame_equal(
        df[frozen.columns].set_index(keys).sort_index(),
        frozen[frozen.method.isin(df.method)].set_index(keys).sort_index(),
    )
    stats = pd.read_csv(ROOT / "results.csv").set_index(keys[:2])
    assert len(stats) == 10
    for col in stats:
        metric, fn = col.rsplit("_", 1)
        actual = df.groupby(keys[:2])[metric].agg(fn)
        np.testing.assert_allclose(stats[col], actual.reindex(stats.index), atol=1e-10)
    for row in df[df["mode"] != "pooled"].itertuples():
        name = "XGBoost" if "Xgb" in row.method else "MLP"
        baseline = df[(df.method == name) & (df.seed == row.seed)].iloc[0]
        for key in ["f1", "pr_auc"]:
            np.testing.assert_allclose(
                getattr(row, key + "_retained_pct"),
                100 * getattr(row, key) / baseline[key],
            )
    assert (ROOT / "results.md").read_text().strip() in Path("README.md").read_text()


def test_rounds():
    cfg = json.loads((ROOT / "configuration.json").read_text())
    cfg.pop("frame_sha256")
    assert cfg == json.loads(Path("configs/daily.json").read_text())
    data = pd.read_csv(ROOT / "convergence.csv")
    ref = pd.read_csv(ROOT.parent / "validation.csv")
    keys = ["method", "mode", "seed", "step"]
    selected = ref[ref.selected & ref.method.isin(data.method)]
    pd.testing.assert_series_equal(
        data.set_index(keys).val_ap.sort_index(),
        selected.set_index(keys).val_ap.sort_index(),
    )
    for (method, mode, _), g in data.groupby(keys[:3]):
        if mode != "pooled":
            np.testing.assert_array_equal(g["round"], np.arange(1, len(g) + 1))
            np.testing.assert_array_equal(
                g.step, g["round"] * (5 if method == "FedXgbBagging" else 1)
            )


def test_publication_files():
    for page in [Path("README.md"), ROOT / "README.md", ROOT.parent / "REPORT.md"]:
        for link in re.findall(r"\]\(([^)]+)\)", page.read_text()):
            if not link.startswith(("https:", "http:", "#")):
                assert (page.parent / link.split("#")[0]).is_file(), link
    images = list(ROOT.glob("*.png"))
    assert len(images) == 12
    for p in images:
        with Image.open(p) as im:
            assert round(im.info["dpi"][0]) == 300
            im.verify()
        assert p.with_suffix(".pdf").read_bytes().startswith(b"%PDF")
        assert ElementTree.parse(p.with_suffix(".svg")).getroot().tag.endswith("svg")
