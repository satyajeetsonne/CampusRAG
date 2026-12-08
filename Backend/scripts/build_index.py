"""Build the local ChromaDB index from one approved PDF.

Run from Backend/:
    python -m scripts.build_index --pdf data/raw/pdfs/calendar.pdf \
        --source-url https://www.example.edu/calendar.pdf
"""

import argparse
import os
from pathlib import Path

from dotenv import load_dotenv

from ingestion.indexer import index_pdf
from vectorstore.chroma_store import ChromaStore


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", required=True, type=Path, help="Local PDF path")
    parser.add_argument(
        "--source-url",
        required=True,
        help="Original public source URL used for citations and stable IDs",
    )
    parser.add_argument("--document-id", help="Optional ID from the document registry")
    parser.add_argument("--document-name", help="Display name used in citations")
    parser.add_argument("--publish-date", default="")
    parser.add_argument("--category", default="")
    args = parser.parse_args()
    if not args.source_url.startswith("https://"):
        parser.error("--source-url must be an HTTPS URL")

    embedding_model = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
    persist_dir = Path(os.getenv("CHROMA_PERSIST_DIR", "./chroma_db"))
    collection_name = os.getenv("CHROMA_COLLECTION", "campusrag_chunks")
    chunk_size = int(os.getenv("CHUNK_SIZE", "800"))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "120"))

    from embeddings.embedding_model import EmbeddingModel

    store = ChromaStore(persist_dir, collection_name)
    embedder = EmbeddingModel(embedding_model)
    result = index_pdf(
        args.pdf,
        source_url=args.source_url,
        store=store,
        embedder=embedder,
        document_id=args.document_id,
        document_name=args.document_name,
        publish_date=args.publish_date,
        category=args.category,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    print(
        f"Indexed {result.chunk_count} chunks for {result.document_id} "
        f"in collection {store.collection_name!r}; "
        f"collection now contains {result.collection_count} chunks."
    )


if __name__ == "__main__":
    main()
