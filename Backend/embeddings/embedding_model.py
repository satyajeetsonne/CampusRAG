"""Shared local embedding wrapper for document and query vectors."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

import torch
import torch.nn.functional as functional

if TYPE_CHECKING:
    from transformers import PreTrainedModel, PreTrainedTokenizerBase


class EmbeddingModel:
    """Mean-pool and normalize a configured Hugging Face transformer model."""

    QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

    def __init__(
        self,
        model_name: str = "BAAI/bge-small-en-v1.5",
        device: str | None = None,
        batch_size: int = 16,
    ) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be greater than zero")
        self.model_name = model_name
        self.query_prefix = (
            self.QUERY_PREFIX if model_name.lower().startswith("baai/bge") else ""
        )
        self.batch_size = batch_size
        self.device = torch.device(
            device or ("cuda" if torch.cuda.is_available() else "cpu")
        )
        from transformers import AutoModel, AutoTokenizer

        self._tokenizer: PreTrainedTokenizerBase = AutoTokenizer.from_pretrained(
            model_name
        )
        self._model: PreTrainedModel = AutoModel.from_pretrained(model_name)
        self._model.to(self.device)
        self._model.eval()

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed document chunks without a query instruction prefix."""
        return self._encode(texts)

    def embed_query(self, text: str) -> list[float]:
        """Embed a query using the model's retrieval instruction prefix."""
        if not text.strip():
            raise ValueError("Query text must not be empty")
        return self._encode([self.query_prefix + text])[0]

    def _encode(self, texts: Sequence[str]) -> list[list[float]]:
        if any(not text.strip() for text in texts):
            raise ValueError("Embedding inputs must not contain empty text")
        if not texts:
            return []

        vectors: list[list[float]] = []
        for offset in range(0, len(texts), self.batch_size):
            batch = list(texts[offset : offset + self.batch_size])
            encoded = self._tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
            )
            encoded = {
                name: tensor.to(self.device) for name, tensor in encoded.items()
            }
            with torch.inference_mode():
                token_vectors = self._model(**encoded).last_hidden_state
                attention_mask = encoded["attention_mask"].unsqueeze(-1).to(
                    token_vectors.dtype
                )
                pooled = (token_vectors * attention_mask).sum(dim=1) / (
                    attention_mask.sum(dim=1).clamp(min=1e-9)
                )
                normalized = functional.normalize(pooled, p=2, dim=1)
            vectors.extend(normalized.cpu().tolist())
        return vectors
