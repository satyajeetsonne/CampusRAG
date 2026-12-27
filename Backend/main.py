from http import HTTPStatus
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.engine import Engine

from api import chat, documents, health, sessions
from config.settings import settings
from database.connection import (
    create_session_factory,
    create_tables,
    engine as default_database_engine,
)
from services.chat_service import AnswerProvider, create_answer_provider
from services.ingestion_interface import StubIngestionInterface
from utils.logger import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)


def create_app(
    database_engine: Engine | None = None,
    answer_provider: AnswerProvider | None = None,
) -> FastAPI:
    app_database_engine = (
        database_engine if database_engine is not None else default_database_engine
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            create_tables(app_database_engine)
        except Exception as exc:
            logger.warning("Database tables could not be created: %s", type(exc).__name__)
        yield

    app = FastAPI(
        title="CampusRAG API",
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.state.database_engine = app_database_engine
    app.state.database_session_factory = (
        create_session_factory(app_database_engine)
        if app_database_engine is not None
        else None
    )
    app.state.answer_provider = (
        answer_provider
        if answer_provider is not None
        else create_answer_provider(settings.use_mock_rag)
    )
    app.state.document_storage_dir = (
        Path(__file__).resolve().parent / "data" / "raw" / "pdfs"
    )
    app.state.ingestion_interface = StubIngestionInterface()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*", "X-Client-ID"],
    )

    for router in (chat.router, sessions.router, documents.router, health.router):
        app.include_router(router, prefix="/api")

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        try:
            status_name = HTTPStatus(exc.status_code).name
        except ValueError:
            status_name = "HTTP_ERROR"
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": status_name, "message": message},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "code": "VALIDATION_ERROR",
                "message": "Request validation failed",
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error("Unhandled application error (%s)", type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content={
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected error occurred",
            },
        )

    return app


app = create_app()
