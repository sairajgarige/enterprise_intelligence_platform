"""OpenAI-compatible HTTP LLM adapter (supports OpenAI, vLLM, Ollama, LiteLLM, Azure)."""

from __future__ import annotations

import httpx

from ai_engine.llm.base import LLMGenerationResult, LLMProvider


class OpenAICompatibleLLMProvider(LLMProvider):
    """Calls any `/chat/completions` endpoint configured solely via environment variables."""

    def __init__(
        self,
        *,
        base_url: str,
        model_name: str,
        api_key: str = "",
        timeout_seconds: float = 30.0,
    ) -> None:
        if not base_url:
            raise ValueError("LLM_API_BASE_URL must be configured for openai_compatible provider.")
        self._base_url = base_url.rstrip("/")
        self._model_name = model_name
        self._api_key = api_key
        self._timeout = timeout_seconds

    @property
    def provider_name(self) -> str:
        return "openai_compatible"

    @property
    def model_name(self) -> str:
        return self._model_name

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,
        temperature: float = 0.1,
        max_new_tokens: int = 256,
    ) -> LLMGenerationResult:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        payload = {
            "model": self._model_name,
            "temperature": temperature,
            "max_tokens": max_new_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
        }
        url = f"{self._base_url}/chat/completions"
        with httpx.Client(timeout=self._timeout) as client:
            response = client.post(url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        content = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage") or {}
        return LLMGenerationResult(
            text=content,
            model_name=data.get("model", self._model_name),
            provider=self.provider_name,
            token_count=usage.get("total_tokens"),
        )
