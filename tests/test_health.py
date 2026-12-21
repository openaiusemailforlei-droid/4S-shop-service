from fastapi.testclient import TestClient

from app.main import app


def test_liveness() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_request_id_is_returned() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live", headers={"X-Request-ID": "test-trace-001"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "test-trace-001"


def test_invalid_request_id_is_replaced() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live", headers={"X-Request-ID": "bad request value"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "bad request value"
