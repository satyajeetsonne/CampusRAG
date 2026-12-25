from fastapi.testclient import TestClient

from config.settings import settings
from main import create_app


def test_health_endpoint_returns_status_and_version() -> None:
    response = TestClient(create_app()).get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.1.0"}


def test_cors_allows_only_configured_origins() -> None:
    client = TestClient(create_app())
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


def test_unknown_route_uses_common_error_format() -> None:
    response = TestClient(create_app()).get("/api/unknown")

    assert response.status_code == 404
    assert response.json() == {"code": "NOT_FOUND", "message": "Not Found"}


def test_validation_error_does_not_include_input_data() -> None:
    app = create_app()

    @app.get("/__test/validation")
    def validation_route(count: int) -> dict[str, int]:
        return {"count": count}

    response = TestClient(app).get("/__test/validation?count=not-an-integer")

    assert response.status_code == 422
    assert response.json() == {
        "code": "VALIDATION_ERROR",
        "message": "Request validation failed",
    }


def test_unexpected_error_does_not_expose_internal_details() -> None:
    app = create_app()

    @app.get("/__test/error")
    def error_route() -> None:
        raise RuntimeError("sensitive internal detail")

    response = TestClient(app, raise_server_exceptions=False).get("/__test/error")

    assert response.status_code == 500
    assert response.json() == {
        "code": "INTERNAL_SERVER_ERROR",
        "message": "An unexpected error occurred",
    }
