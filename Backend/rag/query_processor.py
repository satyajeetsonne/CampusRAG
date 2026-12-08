"""Prepare and embed a user's question for vector retrieval."""

from typing import Protocol


class QueryEmbedder(Protocol):
    def embed_query(self, text: str) -> list[float]: ...


def embed_question(question: str, embedder: QueryEmbedder) -> list[float]:
    cleaned_question = question.strip()
    if not cleaned_question:
        raise ValueError("Question must not be empty")
    return embedder.embed_query(cleaned_question)
