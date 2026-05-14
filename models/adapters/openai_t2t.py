"""OpenAI GPT 系列 t2t 适配器。"""
from __future__ import annotations

import os
import time

from openai import OpenAI

from .base import T2TAdapter
from .types import T2TResult


LANG_NAMES = {
    "zh": "Chinese (Simplified)",
    "en": "English",
    "ja": "Japanese",
    "ko": "Korean",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "ar": "Arabic",
    "vi": "Vietnamese",
    "th": "Thai",
    "id": "Indonesian",
}


class OpenAIT2T(T2TAdapter):
    def __init__(self, model: str = "gpt-4o"):
        self._model = model
        self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        self.name = f"openai/{model}"
        self.model_version = model  # 实际版本以响应为准

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        system_prompt = (
            f"You are a professional translator. Translate the following text from "
            f"{src_name} to {tgt_name}. Output only the translation, no explanations."
        )
        start = time.perf_counter()
        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            temperature=0,
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        translation = (response.choices[0].message.content or "").strip()
        version = getattr(response, "model", self._model)
        usage = response.usage
        return T2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=version,
            metadata={
                "prompt_tokens": getattr(usage, "prompt_tokens", None),
                "completion_tokens": getattr(usage, "completion_tokens", None),
            },
        )

    def health_check(self) -> bool:
        # 不打实际网络（避免在 CI 中花钱）；只校验 client 构造成功
        return self._client is not None
