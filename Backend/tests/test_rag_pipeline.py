from collections.abc import Sequence

import pytest

from ingestion.metadata import make_pdf_chunk_metadata
from rag.citation_manager import SourceCitation
from rag.llm import GeminiLLM, GeminiResponse
from rag.pipeline import AnswerResult, RAGPipeline
from rag.prompt_builder import NO_ANSWER_RESPONSE
from vectorstore.chroma_store import ChromaStore
from vectorstore.retriever import RetrievedChunk, Retriever


class FakeEmbedder:
    def __init__(self) -> None:
        self.received_questions: list[str] = []

    def embed_query(self, text: str) -> list[float]:
        self.received_questions.append(text)
        return [0.25, 0.75]


class FakeRetriever:
    def __init__(self, chunks: list[RetrievedChunk]) -> None:
        self.chunks = chunks
        self.received_embedding: Sequence[float] | None = None
        self.received_top_k: int | None = None

    def retrieve(
        self,
        query_embedding: Sequence[float],
        top_k: int = 5,
    ) -> list[RetrievedChunk]:
        self.received_embedding = query_embedding
        self.received_top_k = top_k
        return self.chunks


class FakeLLM:
    def __init__(self, answer: str) -> None:
        self.answer_text = answer
        self.received_prompt: str | None = None

    def generate(self, prompt: str) -> str:
        self.received_prompt = prompt
        return self.answer_text


def make_chunk(
    chunk_id: str,
    *,
    page: int,
    text: str,
    similarity: float,
) -> RetrievedChunk:
    metadata = make_pdf_chunk_metadata(
        document_id="doc_calendar",
        document_name="Academic Calendar",
        source_url="https://college.example/calendar.pdf",
        page=page,
        chunk_index=page - 1,
        embedding_model="test-model",
    )
    return RetrievedChunk(chunk_id, text, metadata, similarity)


def test_pipeline_embeds_question_and_returns_cited_page() -> None:
    first = make_chunk("chunk-1", page=1, text="Term dates.", similarity=0.8)
    second = make_chunk(
        "chunk-2",
        page=2,
        text="Exact dates may vary with holidays and SPPU guidelines.",
        similarity=0.7,
    )
    embedder = FakeEmbedder()
    retriever = FakeRetriever([first, second])
    llm = FakeLLM("Dates may change due to holidays and SPPU guidelines. [2]")
    pipeline = RAGPipeline(
        embedder=embedder,
        retriever=retriever,
        llm=llm,
        top_k=2,
    )

    result = pipeline.answer(" What does the calendar say about activity dates? ")

    assert embedder.received_questions == [
        "What does the calendar say about activity dates?"
    ]
    assert retriever.received_embedding == [0.25, 0.75]
    assert retriever.received_top_k == 2
    assert llm.received_prompt is not None
    assert "[2] (Academic Calendar, page 2)" in llm.received_prompt
    assert result == AnswerResult(
        "Dates may change due to holidays and SPPU guidelines. [2]",
        True,
        (
            SourceCitation(
                "Academic Calendar",
                2,
                "https://college.example/calendar.pdf",
            ),
        ),
    )


def test_prompt_only_not_found_answer_has_no_sources() -> None:
    embedder = FakeEmbedder()
    retriever = FakeRetriever(
        [make_chunk("chunk-1", page=2, text="Holiday details.", similarity=0.5)]
    )
    llm = FakeLLM(NO_ANSWER_RESPONSE)
    pipeline = RAGPipeline(embedder=embedder, retriever=retriever, llm=llm)

    result = pipeline.answer("What are the hostel fees?")

    assert result.answer == NO_ANSWER_RESPONSE
    assert result.answer_found is False
    assert result.sources == ()
    assert llm.received_prompt is not None
    assert NO_ANSWER_RESPONSE in llm.received_prompt


def test_threshold_skips_gemini_for_low_relevance() -> None:
    embedder = FakeEmbedder()
    retriever = FakeRetriever(
        [make_chunk("chunk-1", page=2, text="Holiday details.", similarity=0.2)]
    )
    llm = FakeLLM("This should not be used.")
    pipeline = RAGPipeline(
        embedder=embedder,
        retriever=retriever,
        llm=llm,
        min_relevance_score=0.4,
    )

    result = pipeline.answer("What are the hostel fees?")

    assert result.answer_found is False
    assert result.sources == ()
    assert llm.received_prompt is None


def test_retriever_returns_only_active_top_k_chunks(tmp_path) -> None:
    store = ChromaStore(tmp_path / "chroma", "retrieval_test")
    active_metadata = make_pdf_chunk_metadata(
        document_id="doc_test",
        document_name="Test document",
        source_url="https://college.example/test.pdf",
        page=1,
        chunk_index=0,
        embedding_model="test-model",
    )
    inactive_metadata = make_pdf_chunk_metadata(
        document_id="doc_test",
        document_name="Test document",
        source_url="https://college.example/test.pdf",
        page=2,
        chunk_index=1,
        embedding_model="test-model",
    )
    inactive_metadata["is_active"] = False
    store.upsert_document(
        ids=["active", "inactive"],
        documents=["Active context", "Inactive context"],
        embeddings=[[1.0, 0.0], [1.0, 0.0]],
        metadatas=[active_metadata, inactive_metadata],
    )

    chunks = Retriever(store).retrieve([1.0, 0.0], top_k=1)

    assert len(chunks) == 1
    assert chunks[0].chunk_id == "active"
    assert chunks[0].cosine_similarity == pytest.approx(1.0)


class FakeGeminiResponse:
    def __init__(self, text: str | None) -> None:
        self._text = text

    @property
    def text(self) -> str | None:
        return self._text


class FakeGeminiModels:
    def __init__(self, response: GeminiResponse) -> None:
        self.response = response
        self.model: str | None = None
        self.contents: str | None = None
        self.config = None

    def generate_content(self, *, model, contents, config):
        self.model = model
        self.contents = contents
        self.config = config
        return self.response


class FakeGeminiClient:
    def __init__(self, response: GeminiResponse) -> None:
        self.models = FakeGeminiModels(response)


def test_gemini_wrapper_passes_model_prompt_and_temperature() -> None:
    client = FakeGeminiClient(FakeGeminiResponse("Grounded answer."))
    llm = GeminiLLM(
        api_key="test-key",
        model_name="test-model",
        temperature=0.2,
        client=client,
    )

    assert llm.generate("Use only this context.") == "Grounded answer."
    assert client.models.model == "test-model"
    assert client.models.contents == "Use only this context."
    assert client.models.config.temperature == 0.2
