"""Google Gemini t2t 适配器。"""
from __future__ import annotations

import os
import time

from google import genai

from .base import T2TAdapter
from .openai_t2t import LANG_NAMES
from .types import T2TResult


class GoogleGeminiT2T(T2TAdapter):
    def __init__(self, model: str = "gemini-2.0-pro-exp"):
        self._model = model
        self._client = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY"))
        self.name = f"google/{model}"
        self.model_version = model

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        prompt = (
            f"Translate the following text from {src_name} to {tgt_name}. "
            f"Output only the translation, no explanations.\n\n{text}"
        )
        start = time.perf_counter()
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        translation = (response.text or "").strip()
        usage = getattr(response, "usage_metadata", None)
        return T2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=self._model,
            metadata={
                "prompt_tokens": getattr(usage, "prompt_token_count", None),
                "completion_tokens": getattr(usage, "candidates_token_count", None),
            },
        )

    def health_check(self) -> bool:
        return self._client is not None
