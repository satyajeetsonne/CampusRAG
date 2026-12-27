"""Boundary for document ingestion operations owned by the ingestion module."""

import time
from pathlib import Path
from typing import Protocol
from uuid import UUID


class IngestionInterface(Protocol):
    def ingest_pdf(self, document_id: UUID, file_path: Path) -> None: ...

    def deactivate_document(self, document_id: UUID) -> None: ...

    def delete_document(self, document_id: UUID) -> None: ...


class StubIngestionInterface:
    """Temporary adapter until the documented ingestion API is available."""

    def ingest_pdf(self, document_id: UUID, file_path: Path) -> None:
        time.sleep(0.05)

    def deactivate_document(self, document_id: UUID) -> None:
        pass

    def delete_document(self, document_id: UUID) -> None:
        pass
