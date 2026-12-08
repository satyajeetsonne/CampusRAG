"""Build scalar metadata matching the shared ChromaDB contract."""

from typing import TypeAlias

MetadataValue: TypeAlias = str | int | float | bool
ChunkMetadata: TypeAlias = dict[str, MetadataValue]


def make_pdf_chunk_metadata(
    *,
    document_id: str,
    document_name: str,
    source_url: str,
    page: int,
    chunk_index: int,
    embedding_model: str,
    publish_date: str = "",
    category: str = "",
) -> ChunkMetadata:
    """Return all required Chroma fields using only scalar values."""
    return {
        "document_id": document_id,
        "document_name": document_name,
        "source_type": "pdf",
        "source_url": source_url,
        "page": page,
        "chunk_index": chunk_index,
        "publish_date": publish_date,
        "category": category,
        "is_active": True,
        "embedding_model": embedding_model,
        "ocr_used": False,
    }
