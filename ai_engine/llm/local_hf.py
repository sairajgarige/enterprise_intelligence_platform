"""Local open-weight Hugging Face Seq2Seq LLM adapter (e.g. google/flan-t5-base)."""

from __future__ import annotations

import logging
import threading
from typing import Any

from ai_engine.llm.base import LLMGenerationResult, LLMProvider

logger = logging.getLogger(__name__)


class LocalHuggingFaceLLMProvider(LLMProvider):
    """Runs a local Hugging Face encoder-decoder model for grounded generation."""

    def __init__(
        self,
        model_name: str = "google/flan-t5-base",
        *,
        local_files_only: bool = False,
    ) -> None:
        self._model_name = model_name
        self._local_files_only = local_files_only
        self._tokenizer: Any = None
        self._model: Any = None
        self._lock = threading.Lock()

    def _load(self) -> tuple[Any, Any]:
        if self._model is not None and self._tokenizer is not None:
            return self._tokenizer, self._model
        with self._lock:
            if self._model is not None and self._tokenizer is not None:
                return self._tokenizer, self._model
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            logger.info("Loading local Hugging Face LLM '%s'", self._model_name)
            try:
                tok = AutoTokenizer.from_pretrained(self._model_name, local_files_only=True)
                mdl = AutoModelForSeq2SeqLM.from_pretrained(self._model_name, local_files_only=True)
            except Exception:
                if self._local_files_only:
                    raise
                tok = AutoTokenizer.from_pretrained(self._model_name, local_files_only=False)
                mdl = AutoModelForSeq2SeqLM.from_pretrained(self._model_name, local_files_only=False)

            mdl.eval()
            self._tokenizer = tok
            self._model = mdl
            return tok, mdl

    @property
    def provider_name(self) -> str:
        return "local_hf"

    @property
    def model_name(self) -> str:
        return self._model_name

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,  # noqa: ARG002 - instruction embedded in compact seq2seq prompt
        temperature: float = 0.1,
        max_new_tokens: int = 256,
    ) -> LLMGenerationResult:
        import torch

        tokenizer, model = self._load()
        inputs = tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        gen_kwargs: dict[str, Any] = {
            "max_new_tokens": max_new_tokens,
            "do_sample": temperature > 0.2,
        }
        if temperature > 0.2:
            gen_kwargs["temperature"] = temperature
        else:
            gen_kwargs["num_beams"] = 2

        with torch.no_grad():
            outputs = model.generate(**inputs, **gen_kwargs)

        text = tokenizer.decode(outputs[0], skip_special_tokens=True).strip()
        token_count = int(outputs.shape[-1]) if hasattr(outputs, "shape") else None
        return LLMGenerationResult(
            text=text,
            model_name=self._model_name,
            provider=self.provider_name,
            token_count=token_count,
        )
