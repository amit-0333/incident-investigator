import pandas as pd

WINDOW = 20  # seconds, the same window the features use


def sources(rows: pd.DataFrame, suspects: list[str], incident: str) -> dict[str, str]:
    """Where each numbered fact came from, in the same order as the facts."""
    end = float(rows.time.iloc[0])
    folder = f"data/incidents/{incident}/telemetry"
    refs = []
    for name in suspects:
        metrics = f"{folder}/{name}_metrics.jsonl"
        refs += [
            f"{metrics} and {name}_spans.jsonl",
            metrics,
            metrics,
            f"{folder}/*_logs.jsonl",
            f"{metrics} and deploy_logs.jsonl",
        ]
    window = f"time {end - WINDOW:.0f} to {end:.0f}"
    return {f"E{number}": f"{ref}, {window}" for number, ref in enumerate(refs, start=1)}