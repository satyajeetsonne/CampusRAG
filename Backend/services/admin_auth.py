"""Admin API key authentication."""

import hmac
from typing import Annotated

from fastapi import Header, HTTPException

from config.settings import settings


def require_admin_key(
    admin_key: Annotated[str | None, Header(alias="X-Admin-Key")] = None,
) -> None:
    configured_key = settings.admin_api_key
    if configured_key is None:
        raise HTTPException(status_code=401, detail="Unauthorized")

    expected = configured_key.get_secret_value()
    if not expected or admin_key is None or not hmac.compare_digest(
        expected.encode("utf-8"), admin_key.encode("utf-8")
    ):
        raise HTTPException(status_code=401, detail="Unauthorized")
