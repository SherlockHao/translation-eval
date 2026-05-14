"""级联 s2s 测试（mock 子组件）。"""
from pathlib import Path
from unittest.mock import MagicMock, patch

from models.adapters.cascaded_s2s import CascadedS2S
from models.adapters.types import Modality, S2TResult


def test_attributes():
    adapter = CascadedS2S()
    assert adapter.modality == Modality.S2S


@patch("models.adapters.cascaded_s2s.WhisperAPIS2T")
@patch("models.adapters.cascaded_s2s.speechsdk")
def test_translate_e2e(mock_sdk, mock_whisper_cls, tmp_path):
    # mock ASR+MT
    mock_whisper = MagicMock()
    mock_whisper.translate.return_value = S2TResult(
        text="Hello",
        latency_ms=100.0,
        model_version="whisper+gpt-4o",
        transcript_source_lang="你好",
    )
    mock_whisper_cls.return_value = mock_whisper

    # mock TTS
    mock_synth = MagicMock()
    mock_result = MagicMock()
    mock_result.audio_data = b"\x00"
    mock_synth.speak_text_async.return_value.get.return_value = mock_result
    mock_sdk.SpeechSynthesizer.return_value = mock_synth
    mock_sdk.SpeechConfig.from_subscription.return_value = MagicMock()

    out_dir = tmp_path / "out"
    out_dir.mkdir()
    adapter = CascadedS2S(output_dir=out_dir)
    result = adapter.translate(Path("/tmp/in.wav"), "zh", "en")
    assert result.text_intermediate == "Hello"
    assert result.audio_path.exists()
