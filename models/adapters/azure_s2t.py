"""Azure Cognitive Services Speech Translation s2t 适配器（端到端语音→文本翻译）。"""
from __future__ import annotations

import os
import time
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from .base import S2TAdapter
from .types import S2TResult


AZURE_LANG = {
    "zh": "zh-CN",
    "en": "en-US",
    "ja": "ja-JP",
    "ko": "ko-KR",
    "de": "de-DE",
    "fr": "fr-FR",
    "es": "es-ES",
}


class AzureSpeechS2T(S2TAdapter):
    def __init__(self):
        self._key = os.environ.get("AZURE_SPEECH_KEY", "")
        self._region = os.environ.get("AZURE_SPEECH_REGION", "eastasia")
        self.name = "microsoft/azure-speech-translation"
        self.model_version = "azure-speech-translation"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult:
        config = speechsdk.translation.SpeechTranslationConfig.from_subscription(
            subscription=self._key, region=self._region
        )
        config.speech_recognition_language = AZURE_LANG.get(src, src)
        config.add_target_language(tgt)

        audio_config = speechsdk.audio.AudioConfig(filename=str(audio_path))
        recognizer = speechsdk.translation.TranslationRecognizer(
            translation_config=config, audio_config=audio_config
        )

        start = time.perf_counter()
        result = recognizer.recognize_once()
        latency_ms = (time.perf_counter() - start) * 1000.0

        if result.reason != speechsdk.ResultReason.TranslatedSpeech:
            return S2TResult(
                text="",
                latency_ms=latency_ms,
                model_version=self.model_version,
                metadata={"error": f"reason={result.reason}"},
            )

        translation = result.translations.get(tgt, "")
        return S2TResult(
            text=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            transcript_source_lang=result.text,
            metadata={"reason": str(result.reason)},
        )

    def health_check(self) -> bool:
        return bool(self._key)
