"""Configurable embedding provider interface."""

from __future__ import annotations

from abc import ABC, abstractmethod


class EmbeddingProvider(ABC):
    """Abstract dense text embedding generator."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Identifier of the backing embedding model."""

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Output embedding vector dimensionality."""

    @abstractmethod
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Encode a batch of document chunk texts into normalized vectors."""

    @abstractmethod
    def embed_query(self, query: str) -> list[float]:
        """Encode a single search query into a normalized vector."""
