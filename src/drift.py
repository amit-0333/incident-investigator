import duckdb
import joblib
import pandas as pd

from src.config import ROOT, load_settings
from src.detect import COLUMNS

LIMIT = 1.0  # a median that moved more than one standard deviation


def drifted(reference: pd.DataFrame, recent: pd.DataFrame) -> dict[str, float]:
    """Medians are used because a few incidents should not count as drift."""
    std = reference[COLUMNS].std().clip(lower=1.0)
    shift = (recent[COLUMNS].median() - reference[COLUMNS].median()).abs() / std
    return {name: round(float(value), 2) for name, value in shift.items() if value > LIMIT}


def main() -> None:
    path = (load_settings().data_dir / "features.parquet").as_posix()
    reference = joblib.load(ROOT / "models" / "detector.joblib")["normal"]
    result = drifted(reference, duckdb.read_parquet(path).df())
    print(f"drift in: {result}" if result else "no drift found")


if __name__ == "__main__":
    main()
    