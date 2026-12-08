"""Extract text from PDFs while preserving 1-based page numbers."""

from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass(frozen=True)
class PDFPage:
    page_number: int
    text: str


def extract_pdf_pages(pdf_path: Path) -> list[PDFPage]:
    """Return each PDF page's text in document order."""
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF does not exist: {pdf_path}")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file: {pdf_path}")

    with pymupdf.open(pdf_path) as document:
        if document.is_encrypted:
            raise ValueError(f"Encrypted PDFs are not supported: {pdf_path}")
        if document.page_count == 0:
            raise ValueError(f"PDF has no pages: {pdf_path}")
        return [
            PDFPage(page_number=index + 1, text=page.get_text("text"))
            for index, page in enumerate(document)
        ]
