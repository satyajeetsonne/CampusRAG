from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator


class ChatRequest(BaseModel):
    session_id: UUID
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]


class SourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    chunk_id: str
    document_id: str
    document_name: str
    page: int | None
    source_url: str | None
    publish_date: date | None
    snippet: Annotated[str, StringConstraints(max_length=300)]
    score: float | None

    @field_validator("snippet", mode="before")
    @classmethod
    def limit_snippet(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("snippet must be a string")
        return value[:300]


class AnswerResult(BaseModel):
    answer: str
    answer_found: bool
    sources: list[SourceResponse]


class ChatResponse(BaseModel):
    message_id: UUID
    session_id: UUID
    answer: str
    answer_found: bool
    sources: list[SourceResponse]


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    message_id: UUID
    session_id: UUID
    role: Literal["user", "assistant"]
    content: str
    answer_found: bool | None
    created_at: datetime
    sources: list[SourceResponse] = Field(default_factory=list)
