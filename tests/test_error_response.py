from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.errors import register_exception_handlers
from app.api.middleware import RequestContextMiddleware


def create_test_app() -> FastAPI:
    test_app = FastAPI()
    test_app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(test_app)

    @test_app.get("/bad-input")
    async def bad_input(required_value: int) -> dict[str, int]:
        return {"required_value": required_value}

    @test_app.get("/http-error")
    async def http_error() -> None:
        raise HTTPException(status_code=404, detail="Resource not found")

    return test_app


def test_validation_error_uses_standard_envelope() -> None:
    with TestClient(create_test_app()) as client:
        response = client.get("/bad-input", params={"required_value": "not-an-int"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["request_id"] == response.headers["X-Request-ID"]
    assert body["error"]["details"]


def test_http_error_uses_standard_envelope() -> None:
    with TestClient(create_test_app()) as client:
        response = client.get("/http-error")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "HTTP_ERROR"
    assert response.json()["error"]["message"] == "Resource not found"
