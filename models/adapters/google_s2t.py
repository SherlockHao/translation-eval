"""Google Cloud STT + Gemini MT 级联 s2t 适配器。"""
from __future__ import annotations

import os
import time
from pathlib import Path

from google import genai
from google.cloud import speech

from .base import S2TAdapter
from .openai_t2t import LANG_NAMES
from .types import S2TResult


GOOGLE_LANG = {
    "zh": "cmn-Hans-CN",
    "en": "en-US",
    "ja": "ja-JP",
    "ko": "ko-KR",
}


class GoogleSTTS2T(S2TAdapter):
    def __init__(self, mt_model: str = "gemini-2.0-pro-exp"):
        self._stt = speech.SpeechClient()
        self._gen = genai.Client(api_key=os.environ.get("GOOGLE_API_KEY"))
        self._mt_model = mt_model
        self.name = f"google/stt+{mt_model}"
        self.model_version = f"google-stt+{mt_model}"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult:
        start = time.perf_counter()
        with open(audio_path, "rb") as f:
            audio_bytes = f.read()

        config = speech.RecognitionConfig(
            language_code=GOOGLE_LANG.get(src, src),
            enable_automatic_punctuation=True,
        )
        audio = speech.RecognitionAudio(content=audio_bytes)
        stt_resp = self._stt.recognize(config=config, audio=audio)
        transcript = " ".join(
            r.alternatives[0].transcript for r in stt_resp.results if r.alternatives
        ).strip()

        src_name = LANG_NAMES.get(src, src)
        tgt_name = LANG_NAMES.get(tgt, tgt)
        prompt = (
            f"Translate from {src_name} to {tgt_name}. Output only the translation.\n\n"
            f"{transcript}"
        )
        gen_resp = self._gen.models.generate_content(
            model=self._mt_model, contents=prompt
        )
        translation = (gen_resp.text or "").strip()
        latency_ms = (time.perf_counter() - start) * 1000.0
        return S2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            transcript_source_lang=transcript,
            metadata={"asr_engine": "google-cloud-speech", "mt_model": self._mt_model},
        )

    def health_check(self) -> bool:
        return self._stt is not None and self._gen is not None
