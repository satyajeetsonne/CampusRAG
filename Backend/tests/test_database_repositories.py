from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config.settings import settings
from database.models import Base
from database.repositories import (
    add_message,
    add_message_sources,
    create_document,
    create_ingestion_job,
    create_session,
    delete_ingestion_job,
    delete_message,
    delete_message_source,
    delete_document,
    delete_session,
    get_document,
    get_ingestion_job,
    get_message_source,
    get_messages,
    get_session,
    list_documents,
    list_ingestion_jobs,
    update_ingestion_job,
    update_message,
    update_document_status,
    update_message_source,
    update_session,
)


@pytest.fixture
def db_session():
    test_url = settings.test_database_url
    assert test_url is not None, "TEST_DATABASE_URL must be configured"

    database_url = test_url.get_secret_value()
    assert database_url

    engine = create_engine(database_url, pool_pre_ping=True)
    with engine.connect():
        pass

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_document_repository_crud(db_session) -> None:
    document = create_document(
        db_session,
        name="Academic Calendar",
        source_type="pdf",
        source_url="https://college.example/calendar.pdf",
        chunk_count=3,
    )

    assert get_document(db_session, document.id) is not None
    assert len(list_documents(db_session)) == 1

    updated = update_document_status(db_session, document.id, "active")
    assert updated is not None
    assert updated.status == "active"
    assert delete_document(db_session, document.id) is True


def test_session_message_and_source_repository_flow(db_session) -> None:
    chat_session = create_session(db_session)
    document = create_document(
        db_session,
        name="Hostel Rules",
        source_type="pdf",
        source_url="https://college.example/hostel.pdf",
    )
    job = create_ingestion_job(
        db_session,
        document_id=document.id,
        status="processing",
    )
    assert get_ingestion_job(db_session, job.id) is not None
    assert list_ingestion_jobs(db_session, document.id) == [job]

    message = add_message(
        db_session,
        session_id=chat_session.id,
        role="assistant",
        content="The hostel rules state...",
        answer_found=True,
    )
    source = add_message_sources(
        db_session,
        message_id=message.id,
        document_id=document.id,
        chunk_id=f"{document.id}_p1_c0",
        page=1,
        score=0.92,
    )

    assert job.status == "processing"
    assert get_session(db_session, chat_session.id) is not None
    assert [item.id for item in get_messages(db_session, chat_session.id)] == [message.id]
    assert source.chunk_id.endswith("_p1_c0")
    assert get_message_source(db_session, source.id) is not None

    updated_job = update_ingestion_job(
        db_session,
        job.id,
        status="completed",
        finished_at=datetime.now(timezone.utc),
    )
    updated_message = update_message(db_session, message.id, content="Updated answer.")

    updated_session = update_session(
        db_session,
        chat_session.id,
        created_at=datetime(2000, 1, 1, tzinfo=timezone.utc),
    )
    updated_source = update_message_source(
        db_session,
        source.id,
        chunk_id="updated_chunk_id",
        score=0.95,
    )

    assert updated_session is not None
    assert updated_session.created_at == datetime(2000, 1, 1, tzinfo=timezone.utc)
    assert updated_source is not None
    assert updated_source.chunk_id == "updated_chunk_id"
    assert updated_source.score == pytest.approx(0.95)
    assert updated_job is not None and updated_job.status == "completed"
    assert updated_message is not None and updated_message.content == "Updated answer."
    assert delete_message_source(db_session, source.id) is True
    assert delete_message(db_session, message.id) is True
    assert delete_ingestion_job(db_session, job.id) is True
    assert delete_session(db_session, chat_session.id) is True
