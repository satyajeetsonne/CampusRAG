"""Orchestrate PDF extraction, chunking, embedding, and ChromaDB writes."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Protocol, Sequence

from ingestion.chunker import chunk_text
from ingestion.metadata import ChunkMetadata, make_pdf_chunk_metadata
from ingestion.pdf_extractor import extract_pdf_pages
from vectorstore.chroma_store import ChromaStore


class DocumentEmbedder(Protocol):
    model_name: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...


@dataclass(frozen=True)
class IngestionResult:
    document_id: str
    chunk_count: int
    collection_count: int


def stable_document_id(source_url: str) -> str:
    """Derive a stable, filesystem-independent ID from a canonical source URL."""
    if not source_url.strip():
        raise ValueError("source_url must not be empty")
    return f"doc_{sha256(source_url.strip().encode('utf-8')).hexdigest()[:12]}"


def index_pdf(
    pdf_path: Path,
    *,
    source_url: str,
    store: ChromaStore,
    embedder: DocumentEmbedder,
    document_id: str | None = None,
    document_name: str | None = None,
    publish_date: str = "",
    category: str = "",
    chunk_size: int = 800,
    chunk_overlap: int = 120,
) -> IngestionResult:
    """Index one PDF; repeated runs upsert the same stable chunk IDs."""
    if not source_url.strip():
        raise ValueError("source_url must not be empty")
    pages = extract_pdf_pages(pdf_path)
    document_id = document_id or stable_document_id(source_url)
    document_name = document_name or pdf_path.stem.replace("_", " ").strip()
    if not document_name:
        raise ValueError("document_name must not be empty")

    chunk_ids: list[str] = []
    documents: list[str] = []
    metadatas: list[ChunkMetadata] = []
    chunk_index = 0
    for page in pages:
        for text in chunk_text(page.text, chunk_size, chunk_overlap):
            chunk_ids.append(f"{document_id}_p{page.page_number}_c{chunk_index}")
            documents.append(text)
            metadatas.append(
                make_pdf_chunk_metadata(
                    document_id=document_id,
                    document_name=document_name,
                    source_url=source_url,
                    page=page.page_number,
                    chunk_index=chunk_index,
                    publish_date=publish_date,
                    category=category,
                    embedding_model=embedder.model_name,
                )
            )
            chunk_index += 1

    if not documents:
        raise ValueError(
            f"No extractable text found in {pdf_path}; OCR is not part of this prototype"
        )

    embeddings = embedder.embed_documents(documents)
    if len(embeddings) != len(documents):
        raise ValueError("Embedding model returned a different number of vectors")
    store.upsert_document(
        ids=chunk_ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    return IngestionResult(
        document_id=document_id,
        chunk_count=len(documents),
        collection_count=store.count(),
    )
