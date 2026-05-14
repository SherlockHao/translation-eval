"""级联 s2s 适配器：ASR (Whisper API) + MT (GPT-4o) + TTS (Azure)。"""
from __future__ import annotations

import hashlib
import os
import time
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from .azure_s2s import AZURE_VOICE
from .base import S2SAdapter
from .openai_s2t import WhisperAPIS2T
from .types import S2SResult


class CascadedS2S(S2SAdapter):
    def __init__(
        self,
        asr_mt_model: str = "gpt-4o",
        output_dir: Path | str = "outputs/s2s_audio",
        **_kwargs,  # 接受 registry 传入的多余配置（如 tts_voice_*）
    ):
        self._s2t = WhisperAPIS2T(mt_model=asr_mt_model)
        self._azure_key = os.environ.get("AZURE_SPEECH_KEY", "")
        self._azure_region = os.environ.get("AZURE_SPEECH_REGION", "eastasia")
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self.name = f"cascaded/whisper+{asr_mt_model}+azure-tts"
        self.model_version = self.name

    def translate(self, audio_path: Path, src: str, tgt: str) -> S2SResult:
        start = time.perf_counter()
        s2t_result = self._s2t.translate(audio_path, src, tgt)
        translation = s2t_result.text

        tts_config = speechsdk.SpeechConfig.from_subscription(
            subscription=self._azure_key, region=self._azure_region
        )
        tts_config.speech_synthesis_voice_name = AZURE_VOICE.get(tgt, AZURE_VOICE["en"])
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=tts_config, audio_config=None)
        synth_result = synthesizer.speak_text_async(translation).get()

        fname = hashlib.sha1(
            f"{audio_path.name}-{src}-{tgt}-{translation}".encode()
        ).hexdigest()[:12]
        out_path = self._output_dir / f"cascaded-{fname}.wav"
        out_path.write_bytes(synth_result.audio_data)

        latency_ms = (time.perf_counter() - start) * 1000.0
        return S2SResult(
            audio_path=out_path,
            text_intermediate=translation,
            latency_ms=latency_ms,
            model_version=self.model_version,
            metadata={
                "asr_mt_latency_ms": s2t_result.latency_ms,
                "source_transcript": s2t_result.transcript_source_lang,
            },
        )

    def health_check(self) -> bool:
        return self._s2t.health_check() and bool(self._azure_key)
