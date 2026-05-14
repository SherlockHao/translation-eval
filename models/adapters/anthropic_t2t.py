"""Anthropic Claude t2t 适配器。"""
from __future__ import annotations

import os
import time

from anthropic import Anthropic

from .base import T2TAdapter
from .openai_t2t import LANG_NAMES
from .types import T2TResult


class AnthropicT2T(T2TAdapter):
    def __init__(self, model: str = "claude-3-7-sonnet-20250219"):
        self._model = model
        self._client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
        self.name = f"anthropic/{model}"
        self.model_version = model

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        system_prompt = (
            f"You are a professional translator. Translate the following text from "
            f"{src_name} to {tgt_name}. Output only the translation, no explanations."
        )
        start = time.perf_counter()
        response = self._client.messages.create(
            model=self._model,
            max_tokens=4096,
            system=system_prompt,
            messages=[{"role": "user", "content": text}],
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        translation = (response.content[0].text if response.content else "").strip()
        version = getattr(response, "model", self._model)
        usage = response.usage
        return T2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=version,
            metadata={
                "input_tokens": getattr(usage, "input_tokens", None),
                "output_tokens": getattr(usage, "output_tokens", None),
            },
        )

    def health_check(self) -> bool:
        return self._client is not None
