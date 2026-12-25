from fastapi import APIRouter, Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from config.settings import settings

router = APIRouter()


@router.get("/health")
def health_check(request: Request) -> dict[str, str]:
    database_status = "ok"
    overall_status = "ok"
    engine = request.app.state.database_engine

    if engine is None:
        database_status = "not_configured"
        overall_status = "degraded"
    else:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError:
            database_status = "down"
            overall_status = "degraded"
        except Exception:
            database_status = "down"
            overall_status = "degraded"

    return {
        "status": overall_status,
        "database": database_status,
        "version": settings.app_version,
    }
