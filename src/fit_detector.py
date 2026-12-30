import json

import duckdb
import joblib

from src.config import ROOT, load_settings
from src.detect import scores, zscore


def main() -> None:
    data_dir = load_settings().data_dir
    table = duckdb.read_parquet((data_dir / "features.parquet").as_posix()).df()
    truth = {p.stem: json.loads(p.read_text()) for p in (data_dir / "truth").glob("inc_*.json")}
    quiet = [
        truth[i]["kind"] == "off" or t <= truth[i]["fault_start"]
        for i, t in zip(table.incident, table.time)
    ]
    normal = table[quiet]
    threshold = float(scores(zscore, normal, normal).quantile(0.99))
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump({"normal": normal, "threshold": threshold}, ROOT / "models" / "detector.joblib")
    print(f"saved models/detector.joblib, threshold {threshold:.1f}")


if __name__ == "__main__":
    main()