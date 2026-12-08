"""Persistent ChromaDB collection for ingested document chunks."""

from pathlib import Path
from typing import Sequence

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection
from chromadb.api.types import QueryResult

from ingestion.metadata import ChunkMetadata


class ChromaStore:
    """Store chunk text, embeddings, stable IDs, and scalar metadata."""

    def __init__(self, persist_dir: Path, collection_name: str) -> None:
        if not collection_name:
            raise ValueError("collection_name must not be empty")
        persist_dir.mkdir(parents=True, exist_ok=True)
        self._client: ClientAPI = chromadb.PersistentClient(path=str(persist_dir))
        self._collection: Collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    @property
    def collection_name(self) -> str:
        return self._collection.name

    def upsert_document(
        self,
        *,
        ids: Sequence[str],
        documents: Sequence[str],
        embeddings: Sequence[Sequence[float]],
        metadatas: Sequence[ChunkMetadata],
    ) -> None:
        """Upsert one document's chunks and remove any stale chunk IDs."""
        lengths = {len(ids), len(documents), len(embeddings), len(metadatas)}
        if len(lengths) != 1:
            raise ValueError("IDs, documents, embeddings, and metadata must align")
        if not ids:
            raise ValueError("Cannot index a document with no chunks")

        document_ids = {metadata["document_id"] for metadata in metadatas}
        if len(document_ids) != 1:
            raise ValueError("All chunks in an upsert must belong to one document")

        document_id = next(iter(document_ids))
        previous = self._collection.get(
            where={"document_id": document_id},
            include=["metadatas"],
        )
        self._collection.upsert(
            ids=list(ids),
            documents=list(documents),
            embeddings=[list(embedding) for embedding in embeddings],
            metadatas=metadatas,
        )
        stale_ids = set(previous["ids"]) - set(ids)
        if stale_ids:
            self._collection.delete(ids=sorted(stale_ids))

    def count(self) -> int:
        """Return the number of chunks currently stored in the collection."""
        return self._collection.count()

    def query(
        self,
        query_embedding: Sequence[float],
        top_k: int,
    ) -> QueryResult:
        """Return the nearest active chunks for an embedded query."""
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")
        if not query_embedding:
            raise ValueError("query_embedding must not be empty")
        return self._collection.query(
            query_embeddings=[list(query_embedding)],
            n_results=top_k,
            where={"is_active": True},
            include=["documents", "metadatas", "distances"],
        )

    def get_document(self, document_id: str) -> dict[str, list]:
        """Return stored chunks and metadata for a document."""
        return self._collection.get(
            where={"document_id": document_id},
            include=["documents", "metadatas"],
        )
