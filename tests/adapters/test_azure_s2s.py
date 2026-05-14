"""Azure Speech Translation s2s 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, patch

from models.adapters.azure_s2s import AzureSpeechTranslationS2S
from models.adapters.types import Modality


def test_attributes():
    adapter = AzureSpeechTranslationS2S()
    assert adapter.modality == Modality.S2S


@patch("models.adapters.azure_s2s.speechsdk")
def test_translate_writes_output_audio(mock_sdk, tmp_path):
    mock_sdk.translation.SpeechTranslationConfig.from_subscription.return_value = MagicMock()
    mock_sdk.audio.AudioConfig.return_value = MagicMock()
    mock_recognizer = MagicMock()
    mock_result = MagicMock()
    mock_result.reason = "TRANSLATED"
    mock_result.text = "你好"
    mock_result.translations = {"en": "Hello"}
    mock_recognizer.recognize_once.return_value = mock_result
    mock_sdk.translation.TranslationRecognizer.return_value = mock_recognizer
    mock_sdk.ResultReason.TranslatedSpeech = "TRANSLATED"

    mock_synth = MagicMock()
    mock_synth_result = MagicMock()
    mock_synth_result.audio_data = b"\x00\x01"
    mock_synth.speak_text_async.return_value.get.return_value = mock_synth_result
    mock_sdk.SpeechSynthesizer.return_value = mock_synth
    mock_sdk.SpeechConfig.from_subscription.return_value = MagicMock()

    out_dir = tmp_path / "s2s_out"
    out_dir.mkdir()
    adapter = AzureSpeechTranslationS2S(output_dir=out_dir)
    result = adapter.translate(Path("/tmp/in.wav"), "zh", "en")
    assert result.text_intermediate == "Hello"
    assert result.audio_path.exists()
