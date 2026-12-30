from pathlib import Path

from services.telemetry import Telemetry
from src.store import peak_memory_mb, to_parquet


def test_json_lines_become_parquet(tmp_path: Path) -> None:
    telemetry = Telemetry("payments", tmp_path / "telemetry")
    telemetry.request("abc", "span1", None, 5.0, True)
    telemetry.write("logs", {"level": "INFO", "trace_id": "abc", "message": "ok"})
    telemetry.flush_metrics(2.0)
    assert to_parquet(tmp_path) == {"logs": 1, "spans": 1, "metrics": 1}
    assert peak_memory_mb(tmp_path)[0][0] == "payments"