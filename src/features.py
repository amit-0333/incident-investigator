import json
from pathlib import Path

import duckdb
import pandas as pd

from services.app import CALLS, PORTS
from src.config import load_settings
from src.store import to_parquet

WINDOW, STEP = 20, 10  # seconds
METRICS = ["latency_ms", "error_rate", "request_rate", "cpu_percent", "memory_mb"]


def load_incident(folder: Path) -> list[pd.DataFrame]:
    to_parquet(folder)
    parquet = (folder / "parquet").as_posix()
    kinds = ["logs", "spans", "metrics"]
    return [duckdb.sql(f"SELECT * FROM '{parquet}/{kind}.parquet'").df() for kind in kinds]


def mean(values: pd.Series) -> float:
    return float(values.mean()) if len(values) else 0.0


def features_at(
    logs: pd.DataFrame, spans: pd.DataFrame, metrics: pd.DataFrame, start: float, now: float
) -> list[dict]:
    # Drop everything after "now" first, so the future can never leak in.
    logs, spans, metrics = [table[table.time <= now] for table in (logs, spans, metrics)]

    # Own time = a span's duration minus the time spent waiting for the services it called.
    children = spans.groupby("parent_id").duration_ms.sum()
    spans = spans.assign(own_ms=spans.duration_ms - spans.span_id.map(children).fillna(0))

    rows = {}
    for name in PORTS:
        history = metrics[metrics.service == name]
        recent = history[history.time > now - WINDOW]
        baseline = history[history.time <= start + WINDOW]
        row = {"service": name, "time": now, "samples": len(recent)}
        for metric in METRICS:
            row[metric] = mean(recent[metric])
            row[f"{metric}_change"] = row[metric] - mean(baseline[metric])

        own = spans[spans.service == name]
        row["own_ms"] = mean(own[own.time > now - WINDOW].own_ms)

        new_logs = logs[logs.time > now - WINDOW]
        mine = new_logs[new_logs.service == name]
        row["log_failed"] = int((mine.message == "request failed").sum())
        row["log_call_failed"] = int(mine.message.str.startswith("call to").sum())
        row["blamed_by_callers"] = int(new_logs.message.str.startswith(f"call to {name} ").sum())
        deploys = logs[(logs.service == name) & (logs.message == "new version deployed")]
        row["deployed"] = int(len(deploys) > 0)
        rows[name] = row

    for name, row in rows.items():
        below = CALLS.get(name, [])
        above = [caller for caller, targets in CALLS.items() if name in targets]
        for label, others in [("down", below), ("up", above)]:
            for metric in ["error_rate", "latency_ms_change"]:
                row[f"{label}_{metric}"] = max((rows[o][metric] for o in others), default=0.0)
    return list(rows.values())


def build(data_dir: Path) -> pd.DataFrame:
    rows = []
    for folder in sorted((data_dir / "incidents").glob("inc_*")):
        if not (folder / "window.json").exists():
            continue
        window = json.loads((folder / "window.json").read_text())
        tables = load_incident(folder)
        now = window["start"] + WINDOW
        while now <= window["end"]:
            for row in features_at(*tables, window["start"], now):
                rows.append({"incident": folder.name, **row})
            now += STEP
    return pd.DataFrame(rows)


def main() -> None:
    data_dir = load_settings().data_dir
    table = build(data_dir)
    target = (data_dir / "features.parquet").as_posix()
    duckdb.from_df(table).write_parquet(target)
    print(f"incidents: {table.incident.nunique()}, rows: {len(table)}, columns: {table.shape[1]}")


if __name__ == "__main__":
    main()