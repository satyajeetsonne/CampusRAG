from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from schemas.chat import ChatMessageResponse


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: UUID
    created_at: datetime


class SessionHistoryResponse(BaseModel):
    session_id: UUID
    messages: list[ChatMessageResponse]
