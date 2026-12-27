from collections.abc import Iterator
from uuid import uuid4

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


def _client_headers(client_id: str | None = None) -> dict[str, str]:
    return {"X-Client-ID": client_id or str(uuid4())}


def test_sessions_are_scoped_to_the_client(client: TestClient) -> None:
    owner_headers = _client_headers()
    other_headers = _client_headers()

    created = client.post("/api/sessions", headers=owner_headers)

    assert created.status_code == 201
    session_id = created.json()["session_id"]
    owner_sessions = client.get("/api/sessions", headers=owner_headers)
    other_sessions = client.get("/api/sessions", headers=other_headers)

    assert [item["session_id"] for item in owner_sessions.json()] == [session_id]
    assert other_sessions.json() == []
    assert (
        client.get(
            f"/api/sessions/{session_id}/messages",
            headers=other_headers,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/sessions/{session_id}",
            headers=other_headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/chat",
            headers=other_headers,
            json={"session_id": session_id, "question": "What is on the calendar?"},
        ).status_code
        == 404
    )


def test_session_endpoints_require_a_client_id(client: TestClient) -> None:
    response = client.get("/api/sessions")

    assert response.status_code == 422
    assert response.json() == {
        "code": "VALIDATION_ERROR",
        "message": "Request validation failed",
    }


def test_chat_response_matches_readme_contract_and_history(
    client: TestClient,
) -> None:
    headers = _client_headers()
    session_id = client.post("/api/sessions", headers=headers).json()["session_id"]

    response = client.post(
        "/api/chat",
        headers=headers,
        json={
            "session_id": session_id,
            "question": "What does the academic calendar say?",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {
        "message_id",
        "session_id",
        "answer",
        "answer_found",
        "sources",
    }
    assert payload["session_id"] == session_id
    assert payload["answer_found"] is True
    assert len(payload["sources"]) == 3
    assert set(payload["sources"][0]) == {
        "chunk_id",
        "document_id",
        "document_name",
        "page",
        "source_url",
        "publish_date",
        "snippet",
        "score",
    }
    assert all(len(source["snippet"]) <= 300 for source in payload["sources"])

    history = client.get(
        f"/api/sessions/{session_id}/messages",
        headers=headers,
    )
    assert history.status_code == 200
    messages = history.json()["messages"]
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[1]["sources"] == payload["sources"]


@pytest.mark.parametrize(
    "question",
    ["", "   ", "x" * 1001],
)
def test_chat_rejects_empty_or_overlong_questions(
    client: TestClient,
    question: str,
) -> None:
    headers = _client_headers()
    session_id = client.post("/api/sessions", headers=headers).json()["session_id"]

    response = client.post(
        "/api/chat",
        headers=headers,
        json={"session_id": session_id, "question": question},
    )

    assert response.status_code == 422
    assert response.json() == {
        "code": "VALIDATION_ERROR",
        "message": "Request validation failed",
    }


def test_chat_accepts_question_of_exactly_1000_characters(
    client: TestClient,
) -> None:
    headers = _client_headers()
    session_id = client.post("/api/sessions", headers=headers).json()["session_id"]

    response = client.post(
        "/api/chat",
        headers=headers,
        json={"session_id": session_id, "question": "x" * 1000},
    )

    assert response.status_code == 200


def test_not_found_answer_has_no_sources(client: TestClient) -> None:
    headers = _client_headers()
    session_id = client.post("/api/sessions", headers=headers).json()["session_id"]

    response = client.post(
        "/api/chat",
        headers=headers,
        json={"session_id": session_id, "question": "What are the hostel fees?"},
    )

    assert response.status_code == 200
    assert response.json()["answer_found"] is False
    assert response.json()["sources"] == []


def test_provider_failure_does_not_persist_half_a_conversation(
    client: TestClient,
    app,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FailingProvider:
        def answer(self, question: str):
            raise RuntimeError("provider internals must not reach the client")

    monkeypatch.setattr(app.state, "answer_provider", FailingProvider())
    headers = _client_headers()
    session_id = client.post("/api/sessions", headers=headers).json()["session_id"]

    response = client.post(
        "/api/chat",
        headers=headers,
        json={"session_id": session_id, "question": "Tell me about the calendar"},
    )

    assert response.status_code == 503
    assert response.json() == {
        "code": "SERVICE_UNAVAILABLE",
        "message": "The answer service is temporarily unavailable",
    }
    history = client.get(
        f"/api/sessions/{session_id}/messages",
        headers=headers,
    )
    assert history.status_code == 200
    assert history.json()["messages"] == []


def test_delete_session_removes_its_messages_and_sources(
    client: TestClient,
) -> None:
    headers = _client_headers()
    session_id = client.post("/api/sessions", headers=headers).json()["session_id"]
    client.post(
        "/api/chat",
        headers=headers,
        json={"session_id": session_id, "question": "Tell me about the calendar"},
    )

    deleted = client.delete(f"/api/sessions/{session_id}", headers=headers)

    assert deleted.status_code == 204
    assert client.get(
        f"/api/sessions/{session_id}/messages",
        headers=headers,
    ).status_code == 404
    assert client.get("/api/sessions", headers=headers).json() == []


def test_cors_preflight_allows_client_id_header(client: TestClient) -> None:
    response = client.options(
        "/api/sessions",
        headers={
            "Origin": settings.allowed_origins[0],
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "x-client-id",
        },
    )

    assert response.status_code == 200
    assert "x-client-id" in response.headers["access-control-allow-headers"].lower()
