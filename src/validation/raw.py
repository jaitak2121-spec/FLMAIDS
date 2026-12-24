"""Rebuild the daily frame in memory and verify it against the frozen artifact."""

import json
import sys
from pathlib import Path
from time import perf_counter

import pandas as pd

from src.unified.daily import extract
from src.unified.run import FRAME

if __name__ == "__main__":
    start = perf_counter()
    df = extract(sys.argv[1])
    elapsed = perf_counter() - start
    pd.testing.assert_frame_equal(df, pd.read_parquet(FRAME))
    print(elapsed)
    Path("docs/validation/raw.json").write_text(
        json.dumps(
            {"archive_to_days_seconds": elapsed, "rows": len(df), "matches": True}
        )
        + "\n"
    )
