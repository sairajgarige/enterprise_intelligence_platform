"""Factory selecting the configured LLM provider adapter."""

from __future__ import annotations

from functools import lru_cache

from ai_engine.llm.base import LLMGenerationResult, LLMProvider
from ai_engine.llm.local_hf import LocalHuggingFaceLLMProvider
from ai_engine.llm.openai_compatible import OpenAICompatibleLLMProvider


class ExtractiveGroundedProvider(LLMProvider):
    """Explicit non-generative extractive mode summarizing top retrieved excerpts verbatim."""

    @property
    def provider_name(self) -> str:
        return "extractive"

    @property
    def model_name(self) -> str:
        return "extractive-retrieval-only"

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,  # noqa: ARG002
        temperature: float = 0.1,  # noqa: ARG002
        max_new_tokens: int = 256,  # noqa: ARG002
    ) -> LLMGenerationResult:
        # Extracts strictly from the supplied context section without inventing content.
        marker = "Authorized document excerpts:\n<documents>\n"
        end_marker = "\n</documents>"
        start = prompt.find(marker)
        if start == -1:
            return LLMGenerationResult(
                text="Insufficient information in the authorized documents.",
                model_name=self.model_name,
                provider=self.provider_name,
                token_count=0,
            )
        body = prompt[start + len(marker) :]
        end = body.find(end_marker)
        context_text = body[:end] if end != -1 else body
        excerpt = context_text[:700].strip()
        if not excerpt:
            return LLMGenerationResult(
                text="Insufficient information in the authorized documents.",
                model_name=self.model_name,
                provider=self.provider_name,
                token_count=0,
            )
        return LLMGenerationResult(
            text=f"Relevant excerpts from authorized documents:\n{excerpt}",
            model_name=self.model_name,
            provider=self.provider_name,
            token_count=len(excerpt.split()),
        )


@lru_cache(maxsize=4)
def get_llm_provider(
    *,
    provider: str,
    model_name: str,
    api_base_url: str = "",
    api_key: str = "",
    timeout_seconds: float = 30.0,
    local_files_only: bool = False,
) -> LLMProvider:
    """Instantiate and cache the configured LLMProvider."""
    if provider == "local_hf":
        return LocalHuggingFaceLLMProvider(
            model_name=model_name,
            local_files_only=local_files_only,
        )
    if provider == "openai_compatible":
        return OpenAICompatibleLLMProvider(
            base_url=api_base_url,
            model_name=model_name,
            api_key=api_key,
            timeout_seconds=timeout_seconds,
        )
    if provider == "extractive":
        return ExtractiveGroundedProvider()
    raise ValueError(f"Unsupported LLM provider: {provider}")
