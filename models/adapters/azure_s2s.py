"""Azure Speech Translation + TTS s2s 适配器（语音翻译后再合成目标语语音）。"""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from .azure_s2t import AZURE_LANG
from .base import S2SAdapter
from .types import S2SResult


AZURE_VOICE = {
    "zh": "zh-CN-XiaoxiaoNeural",
    "en": "en-US-JennyNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "de": "de-DE-KatjaNeural",
    "fr": "fr-FR-DeniseNeural",
    "es": "es-ES-ElviraNeural",
}


class AzureSpeechTranslationS2S(S2SAdapter):
    def __init__(self, output_dir: Path | str = "outputs/s2s_audio"):
        self._key = os.environ.get("AZURE_SPEECH_KEY", "")
        self._region = os.environ.get("AZURE_SPEECH_REGION", "eastasia")
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self.name = "microsoft/azure-speech-translation-s2s"
        self.model_version = "azure-speech-translation"

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2SResult:
        start = time.perf_counter()

        translation_config = speechsdk.translation.SpeechTranslationConfig.from_subscription(
            subscription=self._key, region=self._region
        )
        translation_config.speech_recognition_language = AZURE_LANG.get(src, src)
        translation_config.add_target_language(tgt)

        audio_config = speechsdk.audio.AudioConfig(filename=str(audio_path))
        recognizer = speechsdk.translation.TranslationRecognizer(
            translation_config=translation_config, audio_config=audio_config
        )
        result = recognizer.recognize_once()

        if result.reason != speechsdk.ResultReason.TranslatedSpeech:
            latency_ms = (time.perf_counter() - start) * 1000.0
            return S2SResult(
                audio_path=Path(),
                text_intermediate=None,
                latency_ms=latency_ms,
                model_version=self.model_version,
                metadata={"error": f"reason={result.reason}"},
            )
        translation = result.translations.get(tgt, "")

        # 合成目标语音
        tts_config = speechsdk.SpeechConfig.from_subscription(
            subscription=self._key, region=self._region
        )
        tts_config.speech_synthesis_voice_name = AZURE_VOICE.get(tgt, AZURE_VOICE["en"])
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=tts_config, audio_config=None)
        synth_result = synthesizer.speak_text_async(translation).get()

        fname = hashlib.sha1(
            f"{audio_path.name}-{src}-{tgt}-{translation}".encode()
        ).hexdigest()[:12]
        out_path = self._output_dir / f"{fname}.wav"
        out_path.write_bytes(synth_result.audio_data)

        latency_ms = (time.perf_counter() - start) * 1000.0
        return S2SResult(
            audio_path=out_path,
            text_intermediate=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            metadata={"reason": str(result.reason)},
        )

    def health_check(self) -> bool:
        return bool(self._key)
