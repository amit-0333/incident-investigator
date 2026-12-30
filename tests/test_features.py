import pandas as pd

from src.features import features_at


def test_features_ignore_the_future() -> None:
    logs = pd.DataFrame(
        {"time": [5.0, 99.0], "service": ["orders"] * 2, "message": ["request failed"] * 2}
    )
    spans = pd.DataFrame(
        {
            "time": [5.0, 5.0, 99.0],
            "service": ["orders", "payments", "payments"],
            "span_id": ["a", "b", "c"],
            "parent_id": [None, "a", None],
            "duration_ms": [30.0, 20.0, 900.0],
        }
    )
    metrics = pd.DataFrame(
        {
            "time": [5.0, 99.0],
            "service": ["orders"] * 2,
            "latency_ms": [30.0, 900.0],
            "error_rate": [0.0, 1.0],
            "request_rate": [5.0, 5.0],
            "cpu_percent": [1.0, 90.0],
            "memory_mb": [50.0, 500.0],
        }
    )
    rows = {row["service"]: row for row in features_at(logs, spans, metrics, 0.0, 20.0)}
    assert rows["orders"]["latency_ms"] == 30.0
    assert rows["orders"]["log_failed"] == 1
    assert rows["orders"]["own_ms"] == 10.0
    assert rows["payments"]["own_ms"] == 20.0