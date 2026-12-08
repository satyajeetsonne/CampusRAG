"""Top-K retrieval from the persistent ChromaDB collection."""

from dataclasses import dataclass
from typing import Sequence

from ingestion.metadata import ChunkMetadata
from vectorstore.chroma_store import ChromaStore


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    text: str
    metadata: ChunkMetadata
    cosine_similarity: float


class Retriever:
    """Embed-independent search over active ChromaDB chunks."""

    def __init__(self, store: ChromaStore) -> None:
        self._store = store

    def retrieve(
        self,
        query_embedding: Sequence[float],
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")
        if self._store.count() == 0:
            return []

        results = self._store.query(query_embedding, top_k)
        document_rows = results["documents"]
        metadata_rows = results["metadatas"]
        distance_rows = results["distances"]
        if (
            document_rows is None
            or metadata_rows is None
            or distance_rows is None
            or not document_rows
            or not metadata_rows
            or not distance_rows
        ):
            raise RuntimeError("ChromaDB returned incomplete query results")

        ids = results["ids"][0]
        documents = document_rows[0]
        metadatas = metadata_rows[0]
        distances = distance_rows[0]
        if not (len(ids) == len(documents) == len(metadatas) == len(distances)):
            raise RuntimeError("ChromaDB returned misaligned query results")

        chunks: list[RetrievedChunk] = []
        for chunk_id, text, metadata, distance in zip(
            ids, documents, metadatas, distances
        ):
            if text is None or metadata is None or distance is None:
                raise RuntimeError(f"ChromaDB returned incomplete data for {chunk_id}")
            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    text=text,
                    metadata=metadata,
                    cosine_similarity=1.0 - distance,
                )
            )
        return chunks
