# PART CODE: <write the code your instructor gave you for Part 5>
"""Step 5.1a: sort the sessions by date and split them into CSV files.

    python streaming/split_stream.py [number of files, default 24]
"""
import shutil
import sys

import numpy as np
import pandas as pd

from fitspark import cleaning, config
from fitspark.features import REG_CATEGORICAL, REG_NUMERIC

KEEP = ["sim_session_id", "sim_session_ts", "sim_branch_id", "sim_quantity",
        *REG_NUMERIC, *REG_CATEGORICAL, config.REG_TARGET]


def main(n: int = 24):
    out = config.DATA / "stream"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    df = cleaning.clean_pandas(pd.read_csv(config.SESSIONS_CSV))
    df = df.sort_values(["sim_session_ts", "sim_session_id"])[KEEP]
    for i, idx in enumerate(np.array_split(np.arange(len(df)), n), 1):
        df.iloc[idx].to_csv(out / f"part_{i:03d}.csv", index=False)
    print(f"{len(df)} rows in {n} files: {out}")


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:2]))
