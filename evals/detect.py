import json

import duckdb
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

from src.config import load_settings
from src.detect import forest, scores, zscore
from src.features import STEP, WINDOW

QUANTILE = 0.99  # alarm threshold: above 99% of normal training scores


def is_faulty(incident: str, time: float, truth: dict) -> bool:
    fault = truth[incident]
    if fault["kind"] == "off":
        return False
    return fault["fault_start"] < time <= fault["fault_end"] + WINDOW


def evaluate(method, table: pd.DataFrame, truth: dict) -> dict:
    faulty = np.array([is_faulty(i, t, truth) for i, t in zip(table.incident, table.time)])
    caught, delays, false_alarms, normal_points = {}, [], 0, 0

    # Each incident is tested by a model that never saw it.
    for train, test in GroupKFold(n_splits=5).split(table, groups=table.incident):
        normal = table.iloc[train][~faulty[train]]
        threshold = scores(method, normal, normal).quantile(QUANTILE)
        alarms = scores(method, normal, table.iloc[test]) > threshold

        for incident, series in alarms.groupby(level="incident"):
            times = series.index.get_level_values("time")
            bad = np.array([is_faulty(incident, t, truth) for t in times])
            on = series.to_numpy()
            started = on & ~np.r_[False, on[:-1]]  # count a run of alarms once
            false_alarms += int((started & ~bad).sum())
            normal_points += int((~bad).sum())
            if truth[incident]["kind"] != "off":
                hits = times[on & bad]
                caught[incident] = len(hits) > 0
                if len(hits):
                    delays.append(hits[0] - truth[incident]["fault_start"])

    by_kind = {}
    for incident, hit in caught.items():
        counts = by_kind.setdefault(truth[incident]["kind"], [0, 0])
        counts[0] += hit
        counts[1] += 1
    return {
        "caught": f"{sum(caught.values())} of {len(caught)}",
        "false_alarms_per_hour": round(false_alarms / (normal_points * STEP / 3600), 1),
        "median_seconds_to_detect": round(float(np.median(delays)), 1) if delays else None,
        "by_kind": {kind: f"{hit} of {total}" for kind, (hit, total) in sorted(by_kind.items())},
    }


def main() -> None:
    data_dir = load_settings().data_dir
    table = duckdb.read_parquet((data_dir / "features.parquet").as_posix()).df()
    truth = {p.stem: json.loads(p.read_text()) for p in (data_dir / "truth").glob("inc_*.json")}
    for name, method in [("z-score", zscore), ("isolation forest", forest)]:
        print(name, json.dumps(evaluate(method, table, truth), indent=2))


if __name__ == "__main__":
    main()