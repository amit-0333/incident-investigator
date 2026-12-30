from pathlib import Path

from fastapi.testclient import TestClient

from services.app import create_app


def test_trace_id_is_kept(tmp_path: Path) -> None:
    client = TestClient(create_app("payments", tmp_path))
    response = client.get("/work", headers={"x-trace-id": "abc123"})
    assert response.json()["trace_id"] == "abc123"
    spans = (tmp_path / "telemetry" / "payments_spans.jsonl").read_text()
    assert "abc123" in spans