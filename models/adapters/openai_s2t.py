"""Whisper ASR + GPT MT 组合 s2t 适配器。

Whisper API 可以直接做 "translate to English"，但要去其他目标语必须先 ASR 再 MT。
这里统一用 ASR→MT 的两步管线，便于和其他 s2t 模型公平对比。
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from openai import OpenAI

from .base import S2TAdapter
from .openai_t2t import LANG_NAMES
from .types import S2TResult


class WhisperAPIS2T(S2TAdapter):
    def __init__(self, model: str = "whisper-1", mt_model: str = "gpt-4o"):
        self._asr_model = model
        self._mt_model = mt_model
        self._client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        self.name = f"openai/whisper+{mt_model}"
        self.model_version = f"{model}+{mt_model}"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult:
        start = time.perf_counter()
        with open(audio_path, "rb") as f:
            transcribe = self._client.audio.transcriptions.create(
                model=self._asr_model,
                file=f,
                language=src,
            )
        transcript = (transcribe.text or "").strip()

        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        mt_resp = self._client.chat.completions.create(
            model=self._mt_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        f"You are a professional translator. Translate from "
                        f"{src_name} to {tgt_name}. Output only the translation."
                    ),
                },
                {"role": "user", "content": transcript},
            ],
            temperature=0,
        )
        translation = (mt_resp.choices[0].message.content or "").strip()
        latency_ms = (time.perf_counter() - start) * 1000.0
        usage = mt_resp.usage
        return S2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=f"{self._asr_model}+{getattr(mt_resp, 'model', self._mt_model)}",
            transcript_source_lang=transcript,
            metadata={
                "asr_model": self._asr_model,
                "mt_model": getattr(mt_resp, "model", self._mt_model),
                "mt_prompt_tokens": getattr(usage, "prompt_tokens", None),
                "mt_completion_tokens": getattr(usage, "completion_tokens", None),
            },
        )

    def health_check(self) -> bool:
        return self._client is not None
