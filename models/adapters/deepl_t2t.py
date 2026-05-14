"""DeepL t2t 适配器。"""
from __future__ import annotations

import os
import time

import deepl

from .base import T2TAdapter
from .types import T2TResult


# DeepL 的语言代码需要大写 + 特殊变体
LANG_DEEPL = {
    "zh": "ZH",
    "en": "EN-US",
    "ja": "JA",
    "ko": "KO",
    "de": "DE",
    "fr": "FR",
    "es": "ES",
    "ar": "AR",
    "id": "ID",
}


class DeepLT2T(T2TAdapter):
    def __init__(self):
        self._translator = deepl.Translator(os.environ.get("DEEPL_API_KEY", ""))
        self.name = "deepl/v2"
        self.model_version = "deepl-v2"

    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        src_deepl = LANG_DEEPL.get(src, src.upper())
        tgt_deepl = LANG_DEEPL.get(tgt, tgt.upper())
        start = time.perf_counter()
        result = self._translator.translate_text(
            text, source_lang=src_deepl, target_lang=tgt_deepl
        )
        latency_ms = (time.perf_counter() - start) * 1000.0
        return T2TResult(
            text=result.text,
            latency_ms=latency_ms,
            model_version=self.model_version,
            metadata={
                "detected_source_lang": getattr(result, "detected_source_lang", None),
            },
        )

    def health_check(self) -> bool:
        return self._translator is not None
