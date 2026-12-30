import json
import random

import duckdb
import joblib

from src.config import ROOT, load_settings
from src.rank import fit


def main() -> None:
    data_dir = load_settings().data_dir
    table = duckdb.read_parquet((data_dir / "features.parquet").as_posix()).df()
    truth = {p.stem: json.loads(p.read_text()) for p in (data_dir / "truth").glob("inc_*.json")}
    labels = [(fault["kind"], fault["target"]) for fault in truth.values()]
    random.Random(0).shuffle(labels)  # wrong answers, but each incident keeps its own times
    wrong = {
        name: {**fault, "kind": kind, "target": target}
        for (name, fault), (kind, target) in zip(truth.items(), labels)
    }
    joblib.dump(fit(table, wrong), ROOT / "models" / "bad.joblib")
    print("saved models/bad.joblib")


if __name__ == "__main__":
    main()