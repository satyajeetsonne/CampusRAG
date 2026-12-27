"""Request and response schemas for admin document management."""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


class DocumentPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    publish_date: date | None = None
    source_url: str | None = Field(default=None, max_length=2048)
    status: Literal["active", "outdated"] | None = None

    @model_validator(mode="after")
    def validate_patch_values(self) -> "DocumentPatch":
        if "name" in self.model_fields_set and (
            self.name is None or not self.name.strip()
        ):
            raise ValueError("name cannot be empty")
        if "category" in self.model_fields_set and (
            self.category is None or not self.category.strip()
        ):
            raise ValueError("category cannot be empty")
        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("status cannot be null")
        return self


class IngestionJobResponse(BaseModel):
    job_id: UUID
    status: str
    error_message: str | None
    started_at: datetime | None
    finished_at: datetime | None
    created_at: datetime


class DocumentResponse(BaseModel):
    document_id: UUID
    name: str
    source_type: str
    source_url: str | None
    category: str | None
    publish_date: date | None
    status: str
    chunk_count: int
    created_at: datetime
    ingestion_status: str | None
    error_message: str | None


class DocumentDetailResponse(DocumentResponse):
    ingestion_jobs: list[IngestionJobResponse]
