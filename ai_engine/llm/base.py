"""Configurable LLM provider interface for RAG answer generation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMGenerationResult:
    """Output returned by an LLM generation backend."""

    text: str
    model_name: str
    provider: str
    token_count: int | None = None


class LLMProvider(ABC):
    """Abstract text generation interface decoupling RAG from any specific vendor."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Short identifier of the provider."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Active model name."""

    @abstractmethod
    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,
        temperature: float = 0.1,
        max_new_tokens: int = 256,
    ) -> LLMGenerationResult:
        """Generate a grounded answer for the given prompt."""
