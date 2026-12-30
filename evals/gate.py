import sys

import joblib
import pandas as pd

from src.config import ROOT
from src.rank import diagnose

MINIMUM = 0.9


def accuracy(model: dict, table: pd.DataFrame) -> float:
    right = []
    for _, rows in table.groupby("incident"):
        truth = rows.iloc[0]
        result = diagnose(model, rows)
        ok = result["cause"] == truth.true_cause
        if truth.true_cause != "off":
            ok = ok and result["ranking"][0] == truth.true_service
        right.append(ok)
    return sum(right) / len(right)


def main(path: str) -> None:
    score = accuracy(joblib.load(path), pd.read_csv(ROOT / "evals" / "gate.csv"))
    passed = score >= MINIMUM
    print(f"accuracy {score:.2f}, minimum {MINIMUM}: {'PASS' if passed else 'BLOCKED'}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "models" / "model.joblib"))