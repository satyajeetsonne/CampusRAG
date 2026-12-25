from fastapi import APIRouter

from config.settings import settings

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}
