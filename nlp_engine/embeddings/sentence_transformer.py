"""Sentence Transformers embedding provider with lazy loading and local-cache support."""

from __future__ import annotations

import logging
import threading
from functools import lru_cache
from typing import Any

from nlp_engine.embeddings.base import EmbeddingProvider

logger = logging.getLogger(__name__)


class SentenceTransformerEmbeddingProvider(EmbeddingProvider):
    """Dense vector embeddings backed by a real Sentence Transformers model."""

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        *,
        local_files_only: bool = False,
    ) -> None:
        self._model_name = model_name
        self._local_files_only = local_files_only
        self._model: Any = None
        self._dimension: int | None = None
        self._lock = threading.Lock()

    def _load_model(self) -> Any:
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is not None:
                return self._model
            from sentence_transformers import SentenceTransformer

            logger.info("Loading SentenceTransformer model '%s'", self._model_name)
            try:
                # Prefer local cache first to avoid unnecessary hub round-trips.
                model = SentenceTransformer(self._model_name, local_files_only=True)
            except Exception:
                if self._local_files_only:
                    raise
                model = SentenceTransformer(self._model_name, local_files_only=False)

            self._model = model
            self._dimension = int(model.get_sentence_embedding_dimension())
            return self._model

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def dimension(self) -> int:
        if self._dimension is None:
            self._load_model()
        assert self._dimension is not None
        return self._dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        model = self._load_model()
        vectors = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return [vec.astype("float32").tolist() for vec in vectors]

    def embed_query(self, query: str) -> list[float]:
        return self.embed_documents([query])[0]


@lru_cache(maxsize=4)
def get_embedding_provider(
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
    local_files_only: bool = False,
) -> EmbeddingProvider:
    """Return cached singleton embedding provider for the configured model."""
    return SentenceTransformerEmbeddingProvider(
        model_name=model_name,
        local_files_only=local_files_only,
    )
