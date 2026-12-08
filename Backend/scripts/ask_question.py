"""Ask a question against the local ChromaDB index using Gemini.

Run from Backend/:
    python -m scripts.ask_question "What does the calendar say about activity dates?"
"""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from embeddings.embedding_model import EmbeddingModel
from rag.llm import GeminiLLM
from rag.pipeline import RAGPipeline
from vectorstore.chroma_store import ChromaStore
from vectorstore.retriever import Retriever


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", help="Question to answer from indexed documents")
    args = parser.parse_args()

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", "").strip()
    if not api_key:
        parser.error("Set GEMINI_API_KEY in Backend/.env before querying")
    if not model_name:
        parser.error("Set GEMINI_MODEL in Backend/.env before querying")

    top_k = int(os.getenv("TOP_K", "5"))
    threshold_value = os.getenv("MIN_RELEVANCE_SCORE", "").strip()
    min_relevance_score = float(threshold_value) if threshold_value else None
    temperature = float(os.getenv("LLM_TEMPERATURE", "0.1"))
    embedding_model_name = os.getenv(
        "EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"
    )
    store = ChromaStore(
        Path(os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")),
        os.getenv("CHROMA_COLLECTION", "campusrag_chunks"),
    )
    embedder = EmbeddingModel(embedding_model_name)
    pipeline = RAGPipeline(
        embedder=embedder,
        retriever=Retriever(store),
        llm=GeminiLLM(
            api_key=api_key,
            model_name=model_name,
            temperature=temperature,
        ),
        top_k=top_k,
        min_relevance_score=min_relevance_score,
    )

    result = pipeline.answer(args.question)
    print(result.answer)
    print("\nSources:")
    if not result.sources:
        print("- None")
    for source in result.sources:
        print(
            f"- {source.document_name}, page {source.page} "
            f"({source.source_url})"
        )


if __name__ == "__main__":
    main()
