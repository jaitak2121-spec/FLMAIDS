"""Standalone audit of the pinned PR. All raw files stay in a temporary directory."""

import shutil
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

import indexed_bzip2
import numpy as np
import pandas as pd
from flmaids import aee, centralized_xgb, data, federated_xgb, preprocess

from src.preprocessing.scan import verify
from src.security.report import D


def unpack(archive, root):
    with (
        indexed_bzip2.open(str(archive), parallelization=5) as stream,
        tarfile.open(fileobj=stream, mode="r|", bufsize=2**20) as tar,
    ):
        for item in tar:
            if not item.isfile() or not item.name.startswith(("r4.2/", "answers/")):
                continue
            file = root / item.name
            if not file.resolve().is_relative_to(root.resolve()):
                raise ValueError
            if "license" in item.name.lower():
                print(tar.extractfile(item).read(1600))
                continue
            if file.suffix != ".csv":
                continue
            file.parent.mkdir(exist_ok=True, parents=True)
            with file.open("wb") as out:
                shutil.copyfileobj(tar.extractfile(item), out, 2**20)
            print("Extracted", file.name, flush=True)


def main():
    private = Path("results/security/pr-features.csv.gz")
    if not private.exists():
        archive = Path.home() / "Downloads/r4.2.tar.bz2"
        answers = Path("data/raw/answers.tar.bz2")
        verify(archive, "cf64caa378acb77cd0c608a5576d998c")
        verify(answers, "c0c96eaa06915e417504f932756f58d8")
        with TemporaryDirectory() as folder:
            root = Path(folder)
            unpack(answers, root)
            unpack(archive, root)
            preprocess.build(str(root / "r4.2"), str(root / "answers"), str(private))
    d = data.prepare(path=private)
    assert [len(d[k]["y"]) for k in ("train", "val", "test")] == [230979, 33284, 66189]
    assert len(d["feat_cols"]) == 62
    columns = [
        "model",
        "accuracy",
        "precision",
        "recall",
        "f1",
        "fpr",
        "pr_auc",
        "roc_auc",
        "tp",
        "fp",
        "fn",
        "tn",
        "insiders_detected",
        "balanced_accuracy",
        "threshold",
        "balanced_threshold",
        "best_round",
        "best_iteration",
        "comm_MB_total",
        "train_time_s",
        "aee_fl_crypto_ms",
        "aee_fl_overhead_KB",
    ]
    r, _ = centralized_xgb.run(d, save=False)
    rows = [r]
    policies = []
    for fn in (federated_xgb.run_bagging, federated_xgb.run_cyclic):
        plain = None
        for enabled in (False, True):
            r, s, _, raw = fn(data=d, use_aee=enabled, save=False)
            rows.append(r)
            if enabled:
                np.testing.assert_array_equal(plain, s)
                _, _, policy = aee.evaluate_aee_integration(
                    d["test"]["df"], raw, r["raw_threshold"], r["model"]
                )
                policies.append(
                    {
                        k: v
                        for k, v in policy.items()
                        if isinstance(v, (str, int, float))
                    }
                )
            else:
                plain = s
        pd.DataFrame(rows).reindex(columns=columns).to_csv(
            D / "unseen.csv", index=False
        )
        pd.DataFrame(policies).to_csv(D / "unseen_policy.csv", index=False)


if __name__ == "__main__":
    main()
