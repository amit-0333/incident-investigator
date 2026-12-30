from fastapi.testclient import TestClient

from src.api import app


def test_bad_incident_name_is_refused() -> None:
    assert TestClient(app).post("/investigate/..%5C..").status_code == 404