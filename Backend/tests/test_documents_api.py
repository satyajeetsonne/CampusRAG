from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from config.settings import Settings, settings
from database.repositories import get_document
from main import create_app

ADMIN_KEY = "temporary-test-admin-key"
PDF_CONTENT = b"%PDF-1.7\nfake pdf content"


class RecordingIngestion:
    def __init__(self, app) -> None:
        self.app = app
        self.processing_statuses: list[str] = []
        self.deactivated: list[str] = []
        self.deleted: list[str] = []

    def ingest_pdf(self, document_id, file_path: Path) -> None:
        with self.app.state.database_session_factory() as session:
            document = get_document(session, document_id)
            self.processing_statuses.append(document.status)

    def deactivate_document(self, document_id) -> None:
        self.deactivated.append(str(document_id))

    def delete_document(self, document_id) -> None:
        self.deleted.append(str(document_id))


@pytest.fixture
def document_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "admin_api_key", SecretStr(ADMIN_KEY))
    engine = create_engine(
        URL.create("sqlite", database=str(tmp_path / "test-database.sqlite")),
        connect_args={"check_same_thread": False},
    )
    app = create_app(database_engine=engine)
    app.state.document_storage_dir = tmp_path / "uploaded-pdfs"
    ingestion = RecordingIngestion(app)
    app.state.ingestion_interface = ingestion

    with TestClient(app) as client:
        yield client, app, ingestion
    engine.dispose()


def _upload(client: TestClient, *, filename: str = "calendar.pdf", content=PDF_CONTENT):
    return client.post(
        "/api/documents",
        headers={"X-Admin-Key": ADMIN_KEY},
        data={
            "name": "Academic Calendar",
            "category": "Academic",
            "publish_date": "2026-06-01",
            "source_url": "https://college.example/calendar.pdf",
        },
        files={"file": (filename, content, "application/pdf")},
    )


def test_settings_default_upload_limit_is_25_mb() -> None:
    assert Settings(_env_file=None).max_upload_mb == 25


def test_upload_saves_generated_name_and_tracks_ingestion(document_api) -> None:
    client, app, ingestion = document_api

    response = _upload(client, filename="../../calendar.pdf")

    assert response.status_code == 201
    created = response.json()
    assert created["status"] == "pending"
    assert created["ingestion_status"] == "pending"
    assert created["source_url"] == "https://college.example/calendar.pdf"
    stored_files = list(app.state.document_storage_dir.iterdir())
    assert len(stored_files) == 1
    assert stored_files[0].name != "calendar.pdf"
    assert stored_files[0].read_bytes() == PDF_CONTENT
    assert ingestion.processing_statuses == ["processing"]

    detail = client.get(
        f"/api/documents/{created['document_id']}",
        headers={"X-Admin-Key": ADMIN_KEY},
    )
    assert detail.status_code == 200
    assert detail.json()["status"] == "active"
    assert detail.json()["ingestion_status"] == "completed"
    assert detail.json()["ingestion_jobs"][0]["status"] == "completed"


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("notes.txt", PDF_CONTENT),
        ("notes.pdf", b"not a PDF"),
    ],
)
def test_upload_rejects_wrong_extension_or_content(
    document_api,
    filename: str,
    content: bytes,
) -> None:
    client, app, _ = document_api

    response = _upload(client, filename=filename, content=content)

    assert response.status_code == 400
    assert list(app.state.document_storage_dir.glob("*.pdf")) == []


def test_upload_rejects_file_over_configured_limit(
    document_api,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, app, _ = document_api
    monkeypatch.setattr(settings, "max_upload_mb", 1)

    response = _upload(
        client,
        content=b"%PDF-1.7\n" + b"x" * (1024 * 1024),
    )

    assert response.status_code == 413
    assert list(app.state.document_storage_dir.glob("*.pdf")) == []


def test_all_document_routes_reject_missing_or_wrong_admin_key(
    document_api,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, _, _ = document_api

    monkeypatch.setattr(settings, "admin_api_key", None)
    assert client.get("/api/documents").status_code == 401

    monkeypatch.setattr(settings, "admin_api_key", SecretStr(ADMIN_KEY))
    response = client.get(
        "/api/documents",
        headers={"X-Admin-Key": "wrong-test-key"},
    )

    assert response.status_code == 401
    assert ADMIN_KEY not in response.text

    monkeypatch.setattr(settings, "admin_api_key", SecretStr(""))
    assert client.get(
        "/api/documents",
        headers={"X-Admin-Key": ""},
    ).status_code == 401


def test_failed_ingestion_status_is_visible_to_admin(document_api) -> None:
    client, app, _ = document_api

    class FailingIngestion:
        def ingest_pdf(self, document_id, file_path: Path) -> None:
            raise RuntimeError("ingestion failed")

        def deactivate_document(self, document_id) -> None:
            pass

        def delete_document(self, document_id) -> None:
            pass

    app.state.ingestion_interface = FailingIngestion()
    created = _upload(client).json()

    detail = client.get(
        f"/api/documents/{created['document_id']}",
        headers={"X-Admin-Key": ADMIN_KEY},
    )

    assert detail.status_code == 200
    assert detail.json()["status"] == "failed"
    assert detail.json()["ingestion_status"] == "failed"
    assert detail.json()["error_message"] == "Ingestion failed (RuntimeError)"


def test_patch_reindex_and_delete_document(document_api) -> None:
    client, app, ingestion = document_api
    created = _upload(client).json()
    document_id = created["document_id"]
    headers = {"X-Admin-Key": ADMIN_KEY}

    outdated = client.patch(
        f"/api/documents/{document_id}",
        headers=headers,
        json={"status": "outdated", "category": "Updated"},
    )
    assert outdated.status_code == 200
    assert outdated.json()["status"] == "outdated"
    assert outdated.json()["category"] == "Updated"
    assert ingestion.deactivated == [document_id]

    active = client.patch(
        f"/api/documents/{document_id}",
        headers=headers,
        json={"status": "active"},
    )
    assert active.status_code == 200
    assert active.json()["status"] == "active"

    reindexed = client.post(
        f"/api/documents/{document_id}/reindex",
        headers=headers,
    )
    assert reindexed.status_code == 200
    assert reindexed.json()["status"] == "pending"
    assert len(ingestion.processing_statuses) == 2

    stored_pdf = next(app.state.document_storage_dir.iterdir())
    deleted = client.delete(f"/api/documents/{document_id}", headers=headers)
    assert deleted.status_code == 204
    assert not stored_pdf.exists()
    assert ingestion.deleted == [document_id]
    assert (
        client.get(f"/api/documents/{document_id}", headers=headers).status_code
        == 404
    )
