from pathlib import Path
import sys
from types import SimpleNamespace
from typing import Sequence

import pymupdf
import pytest
import torch

from embeddings.embedding_model import EmbeddingModel
from ingestion.chunker import chunk_text
from ingestion.indexer import index_pdf
from ingestion.pdf_extractor import extract_pdf_pages
from vectorstore.chroma_store import ChromaStore


class DeterministicEmbedder:
    model_name = "test-embedding-model"

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [
            [float(len(text)), float(sum(text.encode("utf-8")) % 997)]
            for text in texts
        ]


def make_pdf(path: Path, page_texts: list[str]) -> None:
    document = pymupdf.open()
    for text in page_texts:
        page = document.new_page()
        page.insert_textbox(
            pymupdf.Rect(50, 50, 550, 780),
            text,
            fontsize=10,
        )
    document.save(path)
    document.close()


def test_extract_pdf_pages_keeps_one_based_page_numbers(tmp_path: Path) -> None:
    pdf_path = tmp_path / "two-pages.pdf"
    make_pdf(pdf_path, ["first page text", "second page text"])

    pages = extract_pdf_pages(pdf_path)

    assert [(page.page_number, page.text.strip()) for page in pages] == [
        (1, "first page text"),
        (2, "second page text"),
    ]


def test_chunk_text_validates_overlap_and_preserves_overlap() -> None:
    chunks = chunk_text("one two three four five six", chunk_size=12, overlap=3)

    assert len(chunks) > 1
    assert all(len(chunk) <= 12 for chunk in chunks)
    assert "four" in " ".join(chunks)
    with pytest.raises(ValueError, match="overlap"):
        chunk_text("text", chunk_size=10, overlap=10)


def test_embedding_wrapper_uses_query_prefix_and_normalizes(monkeypatch) -> None:
    class FakeTokenizer:
        received_texts: list[str] = []

        def __call__(self, texts, **kwargs):
            self.received_texts = texts
            return {
                "input_ids": torch.ones((len(texts), 2), dtype=torch.long),
                "attention_mask": torch.ones((len(texts), 2), dtype=torch.long),
            }

    class FakeModel:
        def to(self, device):
            return self

        def eval(self):
            return self

        def __call__(self, **encoded):
            token_ids = encoded["input_ids"].to(torch.float32)
            vectors = torch.stack((token_ids, token_ids * 2), dim=-1)
            return SimpleNamespace(last_hidden_state=vectors)

    tokenizer = FakeTokenizer()
    transformers_stub = SimpleNamespace(
        AutoTokenizer=SimpleNamespace(from_pretrained=lambda model_name: tokenizer),
        AutoModel=SimpleNamespace(from_pretrained=lambda model_name: FakeModel()),
    )
    monkeypatch.setitem(sys.modules, "transformers", transformers_stub)

    model = EmbeddingModel("BAAI/bge-small-en-v1.5", device="cpu")
    document_vector = model.embed_documents(["chapter text"])
    query_vector = model.embed_query("exam dates")

    assert tokenizer.received_texts == [
        EmbeddingModel.QUERY_PREFIX + "exam dates"
    ]
    assert len(document_vector) == 1
    assert document_vector[0] == pytest.approx(query_vector)
    assert sum(value * value for value in query_vector) == pytest.approx(1.0)


def test_index_pdf_upserts_required_metadata_without_duplicates(
    tmp_path: Path,
) -> None:
    pdf_path = tmp_path / "academic-calendar.pdf"
    make_pdf(pdf_path, ["Academic calendar details " * 40, "Exam dates " * 30])
    store = ChromaStore(tmp_path / "chroma", "test_chunks")
    embedder = DeterministicEmbedder()
    options = {
        "source_url": "https://college.example/academic-calendar.pdf",
        "store": store,
        "embedder": embedder,
        "chunk_size": 120,
        "chunk_overlap": 20,
    }

    first = index_pdf(pdf_path, **options)
    stored = store.get_document(first.document_id)
    second = index_pdf(pdf_path, **options)
    stored_again = store.get_document(first.document_id)

    assert first.chunk_count > 1
    assert second.chunk_count == first.chunk_count
    assert first.collection_count == second.collection_count
    assert stored["ids"] == stored_again["ids"]
    assert len(stored["ids"]) == first.chunk_count
    required_fields = {
        "document_id",
        "document_name",
        "source_type",
        "source_url",
        "page",
        "chunk_index",
        "publish_date",
        "category",
        "is_active",
        "embedding_model",
        "ocr_used",
    }
    for metadata in stored["metadatas"]:
        assert required_fields == metadata.keys()
        assert metadata["source_type"] == "pdf"
        assert metadata["source_url"] == options["source_url"]
        assert metadata["page"] in {1, 2}
        assert metadata["is_active"] is True
        assert metadata["ocr_used"] is False
