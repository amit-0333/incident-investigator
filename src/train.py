import json

import duckdb
import joblib
import mlflow
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold

from src.config import ROOT, load_settings
from src.rank import SETTINGS, diagnose, fit


def check_time(rows: pd.DataFrame, fault: dict) -> float:
    """The moment we diagnose: 20 s into the fault, or mid-recording if there is none."""
    times = sorted(rows.time.unique())
    if fault["kind"] == "off":
        return times[len(times) // 2]
    return next(t for t in times if t >= fault["fault_start"] + 20)


def is_correct(result: dict, fault: dict) -> bool:
    if fault["kind"] == "off":
        return result["cause"] == "off"
    return result["cause"] == fault["kind"] and result["ranking"][0] == fault["target"]


def out_of_fold(table: pd.DataFrame, truth: dict) -> list[tuple[dict, dict]]:
    """Diagnose every incident with a model that never saw it."""
    pairs = []
    for train, test in GroupKFold(n_splits=5).split(table, groups=table.incident):
        model = fit(table.iloc[train], truth)
        for incident, rows in table.iloc[test].groupby("incident"):
            fault = truth[incident]
            now = rows[rows.time == check_time(rows, fault)]
            pairs.append((diagnose(model, now), fault))
    return pairs


def main() -> None:
    data_dir = load_settings().data_dir
    table = duckdb.read_parquet((data_dir / "features.parquet").as_posix()).df()
    truth = {p.stem: json.loads(p.read_text()) for p in (data_dir / "truth").glob("inc_*.json")}

    pairs = out_of_fold(table, truth)
    faults = [(r, f) for r, f in pairs if f["kind"] != "off"]
    quiet = [(r, f) for r, f in pairs if f["kind"] == "off"]
    top1 = sum(r["ranking"][0] == f["target"] for r, f in faults)
    causes = sum(r["cause"] == f["kind"] for r, f in faults)
    no_fault = sum(r["cause"] == "off" for r, f in quiet)
    correct = [is_correct(r, f) for r, f in pairs]

    model = fit(table, truth)
    raws = [r["raw"] for r, _ in pairs]
    if len(set(correct)) == 2:
        model["calibrator"] = LogisticRegression().fit(raws, correct)
        sure = model["calibrator"].predict_proba(raws)[:, 1] >= 0.5
    else:  # nothing to learn from if every answer is right (or every one wrong)
        print("confidence is not calibrated: all answers had the same outcome")
        sure = pd.Series([min(raw) >= 0.5 for raw in raws]).to_numpy()
    confident_wrong = sum(s and not c for s, c in zip(sure, correct))

    print(f"right service (top-1): {top1} of {len(faults)}")
    print(f"right cause: {causes} of {len(faults)}")
    print(f"no-fault recognised: {no_fault} of {len(quiet)}")
    print(f"not sure: {int((~sure).sum())} of {len(pairs)}")
    print(f"confident but wrong: {confident_wrong} of {int(sure.sum())}")

    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump(model, ROOT / "models" / "model.joblib")
    mlflow.set_tracking_uri(f"sqlite:///{(ROOT / 'mlflow.db').as_posix()}")
    with mlflow.start_run():
        mlflow.log_params(SETTINGS)
        mlflow.log_metrics(
            {
                "top1": top1 / len(faults),
                "cause_accuracy": causes / len(faults),
                "no_fault_accuracy": no_fault / len(quiet),
                "confident_wrong": int(confident_wrong),
            }
        )
        mlflow.log_artifact(str(ROOT / "models" / "model.joblib"))
    print("saved models/model.joblib")


if __name__ == "__main__":
    main()