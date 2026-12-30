import json

import duckdb
import pandas as pd

from src.config import ROOT, load_settings
from src.train import check_time


def main() -> None:
    data_dir = load_settings().data_dir  # training incidents only
    table = duckdb.read_parquet((data_dir / "features.parquet").as_posix()).df()
    parts = []
    for incident, rows in table.groupby("incident"):
        fault = json.loads((data_dir / "truth" / f"{incident}.json").read_text())
        now = rows[rows.time == check_time(rows, fault)]
        parts.append(now.assign(true_service=fault["target"], true_cause=fault["kind"]))
    pd.concat(parts).to_csv(ROOT / "evals" / "gate.csv", index=False)
    print(f"saved evals/gate.csv with {len(parts)} incidents")


if __name__ == "__main__":
    main()