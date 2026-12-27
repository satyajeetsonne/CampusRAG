"""CRUD repository functions for relational application data."""

from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import (
    ChatMessage,
    ChatSession,
    Document,
    DocumentStatus,
    IngestionJob,
    MessageSource,
)


def _validate_document_status(status: object) -> str:
    if status not in {item.value for item in DocumentStatus}:
        raise ValueError(f"Invalid document status: {status}")
    return str(status)


def _validate_ingestion_status(status: object) -> str:
    if status not in {"pending", "processing", "completed", "failed"}:
        raise ValueError(f"Invalid ingestion status: {status}")
    return str(status)


def create_document(
    session: Session,
    *,
    name: str,
    source_type: str,
    source_url: str | None = None,
    file_path: str | None = None,
    publish_date: date | None = None,
    category: str | None = None,
    status: str = DocumentStatus.PENDING.value,
    chunk_count: int = 0,
) -> Document:
    _validate_document_status(status)
    document = Document(
        name=name,
        source_type=source_type,
        source_url=source_url,
        file_path=file_path,
        publish_date=publish_date,
        category=category,
        status=status,
        chunk_count=chunk_count,
    )
    session.add(document)
    session.commit()
    session.refresh(document)
    return document


def get_document(session: Session, document_id: UUID) -> Document | None:
    return session.get(Document, document_id)


def list_documents(session: Session) -> list[Document]:
    return list(session.scalars(select(Document).order_by(Document.created_at.desc())))


def update_document_status(session: Session, document_id: UUID, status: str) -> Document | None:
    _validate_document_status(status)
    document = session.get(Document, document_id)
    if document is None:
        return None
    document.status = status
    session.commit()
    session.refresh(document)
    return document


def update_document(
    session: Session,
    document_id: UUID,
    **changes: object,
) -> Document | None:
    document = session.get(Document, document_id)
    if document is None:
        return None
    allowed = {
        "name",
        "source_type",
        "source_url",
        "file_path",
        "publish_date",
        "category",
        "status",
        "chunk_count",
    }
    if "status" in changes:
        _validate_document_status(changes["status"])
    for key, value in changes.items():
        if key in allowed:
            setattr(document, key, value)
    session.commit()
    session.refresh(document)
    return document


def delete_document(session: Session, document_id: UUID) -> bool:
    document = session.get(Document, document_id)
    if document is None:
        return False
    session.delete(document)
    session.commit()
    return True


def create_ingestion_job(
    session: Session,
    *,
    document_id: UUID,
    status: str = DocumentStatus.PENDING.value,
    error_message: str | None = None,
    started_at: datetime | None = None,
    finished_at: datetime | None = None,
) -> IngestionJob:
    _validate_ingestion_status(status)
    job = IngestionJob(
        document_id=document_id,
        status=status,
        error_message=error_message,
        started_at=started_at,
        finished_at=finished_at,
        created_at=datetime.now(timezone.utc),
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


def get_ingestion_job(session: Session, job_id: UUID) -> IngestionJob | None:
    return session.get(IngestionJob, job_id)


def list_ingestion_jobs(session: Session, document_id: UUID | None = None) -> list[IngestionJob]:
    statement = select(IngestionJob).order_by(IngestionJob.created_at.desc())
    if document_id is not None:
        statement = statement.where(IngestionJob.document_id == document_id)
    return list(session.scalars(statement))


def update_ingestion_job(
    session: Session,
    job_id: UUID,
    **changes: object,
) -> IngestionJob | None:
    job = session.get(IngestionJob, job_id)
    if job is None:
        return None
    if "status" in changes:
        _validate_ingestion_status(changes["status"])
    allowed = {"status", "error_message", "started_at", "finished_at"}
    for key, value in changes.items():
        if key in allowed:
            setattr(job, key, value)
    session.commit()
    session.refresh(job)
    return job


def delete_ingestion_job(session: Session, job_id: UUID) -> bool:
    job = session.get(IngestionJob, job_id)
    if job is None:
        return False
    session.delete(job)
    session.commit()
    return True


def create_session(
    session: Session, client_id: UUID | None = None
) -> ChatSession:
    chat_session = (
        ChatSession() if client_id is None else ChatSession(client_id=client_id)
    )
    session.add(chat_session)
    session.commit()
    session.refresh(chat_session)
    return chat_session


def get_session(session: Session, session_id: UUID) -> ChatSession | None:
    return session.get(ChatSession, session_id)


def get_session_for_client(
    session: Session, session_id: UUID, client_id: UUID
) -> ChatSession | None:
    statement = select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.client_id == client_id,
    )
    return session.scalar(statement)


def list_sessions(session: Session) -> list[ChatSession]:
    return list(session.scalars(select(ChatSession).order_by(ChatSession.created_at.desc())))


def list_sessions_for_client(session: Session, client_id: UUID) -> list[ChatSession]:
    statement = (
        select(ChatSession)
        .where(ChatSession.client_id == client_id)
        .order_by(ChatSession.created_at.desc())
    )
    return list(session.scalars(statement))


def update_session(
    session: Session,
    session_id: UUID,
    *,
    created_at: datetime,
) -> ChatSession | None:
    chat_session = session.get(ChatSession, session_id)
    if chat_session is None:
        return None
    chat_session.created_at = created_at
    session.commit()
    session.refresh(chat_session)
    return chat_session


def delete_session(session: Session, session_id: UUID) -> bool:
    chat_session = session.get(ChatSession, session_id)
    if chat_session is None:
        return False
    session.delete(chat_session)
    session.commit()
    return True


def add_message(
    session: Session,
    *,
    session_id: UUID,
    role: str,
    content: str,
    answer_found: bool | None = None,
) -> ChatMessage:
    if role not in {"user", "assistant"}:
        raise ValueError(f"Invalid chat role: {role}")
    message = ChatMessage(
        session_id=session_id,
        role=role,
        content=content,
        answer_found=answer_found,
    )
    session.add(message)
    session.commit()
    session.refresh(message)
    return message


def get_message(session: Session, message_id: UUID) -> ChatMessage | None:
    return session.get(ChatMessage, message_id)


def get_messages(session: Session, session_id: UUID) -> list[ChatMessage]:
    statement = (
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
    )
    return list(session.scalars(statement))


def update_message(
    session: Session,
    message_id: UUID,
    **changes: object,
) -> ChatMessage | None:
    message = session.get(ChatMessage, message_id)
    if message is None:
        return None
    if "role" in changes and changes["role"] not in {"user", "assistant"}:
        raise ValueError(f"Invalid chat role: {changes['role']}")
    allowed = {"role", "content", "answer_found"}
    for key, value in changes.items():
        if key in allowed:
            setattr(message, key, value)
    session.commit()
    session.refresh(message)
    return message


def delete_message(session: Session, message_id: UUID) -> bool:
    message = session.get(ChatMessage, message_id)
    if message is None:
        return False
    session.delete(message)
    session.commit()
    return True


def add_message_sources(
    session: Session,
    *,
    message_id: UUID,
    document_id: UUID | str,
    chunk_id: str,
    page: int | None = None,
    document_name: str = "",
    source_url: str | None = None,
    publish_date: date | None = None,
    snippet: str = "",
    score: float | None = None,
) -> MessageSource:
    source = MessageSource(
        message_id=message_id,
        document_id=str(document_id),
        document_name=document_name,
        chunk_id=chunk_id,
        page=page,
        source_url=source_url,
        publish_date=publish_date,
        snippet=snippet[:300],
        score=score,
    )
    session.add(source)
    session.commit()
    session.refresh(source)
    return source


def get_message_source(session: Session, source_id: UUID) -> MessageSource | None:
    return session.get(MessageSource, source_id)


def get_message_sources(session: Session, message_id: UUID) -> list[MessageSource]:
    statement = select(MessageSource).where(MessageSource.message_id == message_id)
    return list(session.scalars(statement))


def update_message_source(
    session: Session,
    source_id: UUID,
    **changes: object,
) -> MessageSource | None:
    source = session.get(MessageSource, source_id)
    if source is None:
        return None
    allowed = {
        "message_id",
        "document_id",
        "document_name",
        "chunk_id",
        "page",
        "source_url",
        "publish_date",
        "snippet",
        "score",
    }
    unknown = changes.keys() - allowed
    if unknown:
        raise ValueError(f"Unsupported message source fields: {', '.join(sorted(unknown))}")
    if "page" in changes and changes["page"] is not None and changes["page"] < -1:
        raise ValueError("page must be -1 or greater")
    for key, value in changes.items():
        if key == "document_id":
            value = str(value)
        elif key == "snippet":
            if not isinstance(value, str):
                raise ValueError("snippet must be a string")
            value = value[:300]
        setattr(source, key, value)
    session.commit()
    session.refresh(source)
    return source


def delete_message_source(session: Session, source_id: UUID) -> bool:
    source = session.get(MessageSource, source_id)
    if source is None:
        return False
    session.delete(source)
    session.commit()
    return True
