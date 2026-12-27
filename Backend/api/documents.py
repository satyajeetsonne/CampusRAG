"""Admin endpoints for uploading and managing documents."""

from datetime import date
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from sqlalchemy.orm import Session

from config.settings import settings
from database.connection import get_db
from database.models import Document, IngestionJob
from database.repositories import (
    create_ingestion_job,
    delete_document as remove_document_record,
    delete_ingestion_job,
    get_document,
    list_documents,
    list_ingestion_jobs,
    update_document,
    update_document_status,
)
from schemas.documents import (
    DocumentDetailResponse,
    DocumentPatch,
    DocumentResponse,
    IngestionJobResponse,
)
from services.admin_auth import require_admin_key
from services.document_service import (
    SessionFactory,
    process_document,
    register_document,
)
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(dependencies=[Depends(require_admin_key)])


def _response_for_document(
    document: Document,
    jobs: list[IngestionJob],
) -> DocumentResponse:
    latest_job = jobs[0] if jobs else None
    return DocumentResponse(
        document_id=document.id,
        name=document.name,
        source_type=document.source_type,
        source_url=document.source_url,
        category=document.category,
        publish_date=document.publish_date,
        status=document.status,
        chunk_count=document.chunk_count,
        created_at=document.created_at,
        ingestion_status=latest_job.status if latest_job else None,
        error_message=latest_job.error_message if latest_job else None,
    )


def _storage_directory(request: Request) -> Path:
    return Path(request.app.state.document_storage_dir).resolve()


def _stored_pdf_path(document_path: str | None, storage_dir: Path) -> Path | None:
    if document_path is None:
        return None

    path = Path(document_path).resolve()
    if path.parent != storage_dir.resolve() or path.suffix.lower() != ".pdf":
        raise HTTPException(status_code=500, detail="Stored PDF path is invalid")
    return path


def _schedule_ingestion(
    request: Request,
    background_tasks: BackgroundTasks,
    *,
    document_id: UUID,
    job_id: UUID,
    file_path: Path,
) -> None:
    session_factory: SessionFactory | None = (
        request.app.state.database_session_factory
    )
    if session_factory is None:
        raise HTTPException(status_code=503, detail="Database is unavailable")
    background_tasks.add_task(
        process_document,
        document_id,
        job_id,
        file_path,
        session_factory,
        request.app.state.ingestion_interface,
    )


@router.post("/documents", response_model=DocumentResponse, status_code=201)
def upload_document(
    request: Request,
    background_tasks: BackgroundTasks,
    database: Annotated[Session, Depends(get_db)],
    file: UploadFile = File(...),
    name: str = Form(..., min_length=1, max_length=255),
    category: str = Form(..., min_length=1, max_length=100),
    publish_date: date = Form(...),
    source_url: str | None = Form(default=None, max_length=2048),
) -> DocumentResponse:
    original_name = file.filename or ""
    if Path(original_name).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    content = file.file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the maximum upload size of {settings.max_upload_mb} MB",
        )
    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="Uploaded file content is not a PDF")
    if not name.strip() or not category.strip():
        raise HTTPException(status_code=422, detail="Name and category cannot be empty")

    storage_dir = _storage_directory(request)
    storage_dir.mkdir(parents=True, exist_ok=True)
    file_path = storage_dir / f"{uuid4().hex}.pdf"
    file_path.write_bytes(content)
    try:
        document, job = register_document(
            database,
            name=name.strip(),
            category=category.strip(),
            publish_date=publish_date,
            source_url=source_url,
            file_path=file_path,
        )
        _schedule_ingestion(
            request,
            background_tasks,
            document_id=document.id,
            job_id=job.id,
            file_path=file_path,
        )
    except Exception:
        file_path.unlink(missing_ok=True)
        raise

    return _response_for_document(document, [job])


@router.get("/documents", response_model=list[DocumentResponse])
def get_documents(
    database: Annotated[Session, Depends(get_db)],
) -> list[DocumentResponse]:
    documents = list_documents(database)
    all_jobs = list_ingestion_jobs(database)
    latest_jobs = {}
    for job in all_jobs:
        latest_jobs.setdefault(job.document_id, job)
    return [
        _response_for_document(
            document,
            [latest_jobs[document.id]] if document.id in latest_jobs else [],
        )
        for document in documents
    ]


@router.get(
    "/documents/{document_id}",
    response_model=DocumentDetailResponse,
)
def get_document_detail(
    document_id: UUID,
    database: Annotated[Session, Depends(get_db)],
) -> DocumentDetailResponse:
    document = get_document(database, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    jobs = list_ingestion_jobs(database, document_id)
    return DocumentDetailResponse(
        **_response_for_document(document, jobs).model_dump(),
        ingestion_jobs=[
            IngestionJobResponse(
                job_id=job.id,
                status=job.status,
                error_message=job.error_message,
                started_at=job.started_at,
                finished_at=job.finished_at,
                created_at=job.created_at,
            )
            for job in jobs
        ],
    )


@router.patch("/documents/{document_id}", response_model=DocumentResponse)
def patch_document(
    document_id: UUID,
    patch: DocumentPatch,
    request: Request,
    database: Annotated[Session, Depends(get_db)],
) -> DocumentResponse:
    changes = patch.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No document changes supplied")

    document = get_document(database, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")

    if changes.get("status") == "outdated":
        try:
            request.app.state.ingestion_interface.deactivate_document(document_id)
        except Exception as exc:
            logger.warning(
                "Document deactivation failed for %s (%s)",
                document_id,
                type(exc).__name__,
            )
            raise HTTPException(
                status_code=503,
                detail="Document could not be deactivated",
            ) from None

    if "name" in changes:
        changes["name"] = changes["name"].strip()
    if "category" in changes:
        changes["category"] = changes["category"].strip()
    updated = update_document(database, document_id, **changes)
    if updated is None:
        raise HTTPException(status_code=404, detail="Document not found")
    jobs = list_ingestion_jobs(database, document_id)
    return _response_for_document(updated, jobs)


@router.post("/documents/{document_id}/reindex", response_model=DocumentResponse)
def reindex_document(
    document_id: UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    database: Annotated[Session, Depends(get_db)],
) -> DocumentResponse:
    document = get_document(database, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    file_path = _stored_pdf_path(
        document.file_path,
        _storage_directory(request),
    )
    if file_path is None or not file_path.is_file():
        raise HTTPException(status_code=409, detail="Document has no stored PDF to re-index")

    job = create_ingestion_job(
        database,
        document_id=document_id,
        status="pending",
    )
    try:
        update_document_status(database, document_id, "pending")
        _schedule_ingestion(
            request,
            background_tasks,
            document_id=document_id,
            job_id=job.id,
            file_path=file_path,
        )
    except Exception:
        delete_ingestion_job(database, job.id)
        raise

    updated = get_document(database, document_id)
    if updated is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return _response_for_document(updated, [job])


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(
    document_id: UUID,
    request: Request,
    database: Annotated[Session, Depends(get_db)],
) -> Response:
    document = get_document(database, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    stored_file = _stored_pdf_path(
        document.file_path,
        _storage_directory(request),
    )

    try:
        request.app.state.ingestion_interface.delete_document(document_id)
    except Exception as exc:
        logger.warning(
            "Document deletion from ingestion store failed for %s (%s)",
            document_id,
            type(exc).__name__,
        )
        raise HTTPException(
            status_code=503,
            detail="Document could not be removed from the ingestion store",
        ) from None

    if stored_file is not None and stored_file.exists():
        stored_file.unlink()
    if not remove_document_record(database, document_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return Response(status_code=204)
