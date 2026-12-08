"""Retrieve context, generate a grounded answer, and attach source citations."""

from dataclasses import dataclass
from math import isfinite
from typing import Protocol, Sequence

from rag.citation_manager import SourceCitation, build_sources
from rag.prompt_builder import NO_ANSWER_RESPONSE, build_prompt
from rag.query_processor import QueryEmbedder, embed_question
from vectorstore.retriever import RetrievedChunk


class ChunkRetriever(Protocol):
    def retrieve(
        self,
        query_embedding: Sequence[float],
        top_k: int = 5,
    ) -> list[RetrievedChunk]: ...


class TextGenerator(Protocol):
    def generate(self, prompt: str) -> str: ...


@dataclass(frozen=True)
class AnswerResult:
    answer: str
    answer_found: bool
    sources: tuple[SourceCitation, ...]


class RAGPipeline:
    def __init__(
        self,
        *,
        embedder: QueryEmbedder,
        retriever: ChunkRetriever,
        llm: TextGenerator,
        top_k: int = 5,
        min_relevance_score: float | None = None,
    ) -> None:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")
        if min_relevance_score is not None and (
            not isfinite(min_relevance_score)
            or not -1.0 <= min_relevance_score <= 1.0
        ):
            raise ValueError("min_relevance_score must be between -1 and 1")
        self._embedder = embedder
        self._retriever = retriever
        self._llm = llm
        self._top_k = top_k
        self._min_relevance_score = min_relevance_score

    def answer(self, question: str) -> AnswerResult:
        query_embedding = embed_question(question, self._embedder)
        chunks = self._retriever.retrieve(query_embedding, self._top_k)
        if not chunks or (
            self._min_relevance_score is not None
            and chunks[0].cosine_similarity < self._min_relevance_score
        ):
            return AnswerResult(NO_ANSWER_RESPONSE, False, ())

        response = self._llm.generate(build_prompt(question, chunks)).strip()
        if not response:
            raise RuntimeError("Gemini returned an empty answer")
        if " ".join(response.strip("\"'").split()).casefold() == (
            NO_ANSWER_RESPONSE.casefold()
        ):
            return AnswerResult(NO_ANSWER_RESPONSE, False, ())
        return AnswerResult(response, True, build_sources(response, chunks))
