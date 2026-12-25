from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from fastapi.testclient import TestClient

from config.settings import settings
from main import create_app


@pytest.fixture
def test_database_engine() -> Iterator[Engine]:
    test_url = settings.test_database_url
    assert test_url is not None, "TEST_DATABASE_URL must be configured"
    database_engine = create_engine(test_url.get_secret_value(), pool_pre_ping=True)
    try:
        with database_engine.connect():
            pass
        yield database_engine
    finally:
        database_engine.dispose()


@pytest.fixture
def app(test_database_engine: Engine):
    return create_app(database_engine=test_database_engine)


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint_returns_status_and_version(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["version"] == "0.1.0"
    assert payload["status"] in {"ok", "degraded"}
    assert payload["database"] in {"ok", "down", "not_configured"}


def test_cors_allows_only_configured_origins(client: TestClient) -> None:
    allowed = client.get(
        "/api/health",
        headers={"Origin": settings.allowed_origins[0]},
    )
    denied = client.get(
        "/api/health",
        headers={"Origin": "https://not-allowed.example"},
    )

    assert allowed.headers["access-control-allow-origin"] == settings.allowed_origins[0]
    assert "access-control-allow-origin" not in denied.headers


def test_unknown_route_uses_common_error_format(client: TestClient) -> None:
    response = client.get("/api/unknown")

    assert response.status_code == 404
    assert response.json() == {"code": "NOT_FOUND", "message": "Not Found"}


def test_validation_error_does_not_include_input_data(app, client: TestClient) -> None:

    @app.get("/__test/validation")
    def validation_route(count: int) -> dict[str, int]:
        return {"count": count}

    response = client.get("/__test/validation?count=not-an-integer")

    assert response.status_code == 422
    assert response.json() == {
        "code": "VALIDATION_ERROR",
        "message": "Request validation failed",
    }


def test_unexpected_error_does_not_expose_internal_details(app) -> None:
    @app.get("/__test/error")
    def error_route() -> None:
        raise RuntimeError("sensitive internal detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/__test/error")

    assert response.status_code == 500
    assert response.json() == {
        "code": "INTERNAL_SERVER_ERROR",
        "message": "An unexpected error occurred",
    }


def test_health_reports_database_down_without_crashing(
    client: TestClient,
    app,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class UnavailableEngine:
        def connect(self):
            raise RuntimeError("database unavailable")

    monkeypatch.setattr(app.state, "database_engine", UnavailableEngine())

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["database"] == "down"
