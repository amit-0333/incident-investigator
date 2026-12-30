import sys

import duckdb
import joblib

from src.config import ROOT, load_settings
from src.rank import diagnose


def main(incident: str) -> None:
    model = joblib.load(ROOT / "models" / "model.joblib")
    path = (load_settings().data_dir / "features.parquet").as_posix()
    table = duckdb.read_parquet(path).df()
    rows = table[table.incident == incident]
    times = sorted(rows.time.unique())
    result = diagnose(model, rows[rows.time == times[len(times) // 2]])
    result.pop("raw")
    print(result)


if __name__ == "__main__":
    main(sys.argv[1])