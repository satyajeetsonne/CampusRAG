"""SQLAlchemy engine, session factory, and FastAPI database dependency."""

from collections.abc import Iterator

from fastapi import Request
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from config.settings import settings


def _database_url(value: SecretStr | None) -> str | None:
    if value is None:
        return None
    return value.get_secret_value()


DATABASE_URL = _database_url(settings.database_url)

engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None

if DATABASE_URL:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def create_database_engine(database_url: str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)


def create_session_factory(bind_engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=bind_engine, autoflush=False, expire_on_commit=False)


def create_tables(bind_engine: Engine | None = None) -> None:
    target_engine = bind_engine if bind_engine is not None else engine
    if target_engine is None:
        return
    from database.models import Base

    Base.metadata.create_all(bind=target_engine)


def get_db(request: Request) -> Iterator[Session]:
    factory = getattr(request.app.state, "database_session_factory", SessionLocal)
    if factory is None:
        raise RuntimeError("DATABASE_URL is not configured")
    session = factory()
    try:
        yield session
    finally:
        session.close()
