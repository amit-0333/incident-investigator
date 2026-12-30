from pathlib import Path

from fastapi.testclient import TestClient

from services.app import create_app

SECRET_WORDS = ["fault", "switch", "strength", "_control", "latency", "crash", "leak", "config"]


def test_errors_switch_works_and_leaves_no_trace(tmp_path: Path) -> None:
    client = TestClient(create_app("payments", tmp_path))
    client.post("/_control", json={"kind": "errors", "strength": 1.0})
    assert client.get("/work").status_code == 500
    client.post("/_control", json={"kind": "off"})
    assert client.get("/work").status_code == 200

    written = "".join(file.read_text() for file in (tmp_path / "telemetry").iterdir())
    assert not [word for word in SECRET_WORDS if word in written.lower()]