"""Document registration and background ingestion lifecycle."""

from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from database.models import Document, IngestionJob
from database.repositories import (
    create_document,
    create_ingestion_job,
    delete_document,
    get_document,
    get_ingestion_job,
)
from services.ingestion_interface import IngestionInterface
from utils.logger import get_logger

logger = get_logger(__name__)

SessionFactory = sessionmaker[Session]


def register_document(
    session: Session,
    *,
    name: str,
    category: str,
    publish_date: date,
    source_url: str | None,
    file_path: Path,
) -> tuple[Document, IngestionJob]:
    document = create_document(
        session,
        name=name,
        source_type="pdf",
        source_url=source_url,
        file_path=str(file_path),
        publish_date=publish_date,
        category=category,
        status="pending",
    )
    try:
        job = create_ingestion_job(
            session,
            document_id=document.id,
            status="pending",
        )
    except Exception:
        delete_document(session, document.id)
        raise
    return document, job


def process_document(
    document_id: UUID,
    job_id: UUID,
    file_path: Path,
    session_factory: SessionFactory,
    ingestion: IngestionInterface,
) -> None:
    with session_factory() as session:
        document = get_document(session, document_id)
        job = get_ingestion_job(session, job_id)
        if document is None or job is None:
            return
        document.status = "processing"
        job.status = "processing"
        job.started_at = datetime.now(timezone.utc)
        job.error_message = None
        session.commit()

    try:
        ingestion.ingest_pdf(document_id, file_path)
    except Exception as exc:
        error_message = f"Ingestion failed ({type(exc).__name__})"
        logger.warning(
            "Document ingestion failed for %s (%s)",
            document_id,
            type(exc).__name__,
        )
        with session_factory() as session:
            document = get_document(session, document_id)
            job = get_ingestion_job(session, job_id)
            if document is not None:
                document.status = "failed"
            if job is not None:
                job.status = "failed"
                job.error_message = error_message
                job.finished_at = datetime.now(timezone.utc)
            session.commit()
        return

    with session_factory() as session:
        document = get_document(session, document_id)
        job = get_ingestion_job(session, job_id)
        if document is not None:
            document.status = "active"
        if job is not None:
            job.status = "completed"
            job.finished_at = datetime.now(timezone.utc)
        session.commit()
