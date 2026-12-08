"""Build citations only from retrieved chunk metadata."""

import re
from dataclasses import dataclass

from vectorstore.retriever import RetrievedChunk


@dataclass(frozen=True)
class SourceCitation:
    document_name: str
    page: int
    source_url: str


_CITATION_PATTERN = re.compile(r"\[(\d+)\]")


def build_sources(
    answer: str,
    chunks: list[RetrievedChunk],
) -> tuple[SourceCitation, ...]:
    cited_indexes = {
        int(match.group(1)) - 1
        for match in _CITATION_PATTERN.finditer(answer)
        if 1 <= int(match.group(1)) <= len(chunks)
    }
    selected_chunks = (
        [chunks[index] for index in sorted(cited_indexes)]
        if cited_indexes
        else chunks
    )

    sources: list[SourceCitation] = []
    seen: set[tuple[str, int, str]] = set()
    for chunk in selected_chunks:
        document_name = chunk.metadata.get("document_name")
        page = chunk.metadata.get("page")
        source_url = chunk.metadata.get("source_url")
        if (
            not isinstance(document_name, str)
            or not isinstance(page, int)
            or not isinstance(source_url, str)
            or not source_url.strip()
        ):
            raise RuntimeError(
                f"Retrieved chunk {chunk.chunk_id} is missing source metadata"
            )
        key = (document_name, page, source_url)
        if key not in seen:
            seen.add(key)
            sources.append(
                SourceCitation(
                    document_name=document_name,
                    page=page,
                    source_url=source_url,
                )
            )
    return tuple(sources)
