"""Azure Speech s2t 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, patch

from models.adapters.azure_s2t import AzureSpeechS2T
from models.adapters.types import Modality


def test_attributes():
    adapter = AzureSpeechS2T()
    assert adapter.modality == Modality.S2T
    assert "azure" in adapter.name.lower()


@patch("models.adapters.azure_s2t.speechsdk")
def test_translate(mock_sdk):
    mock_config = MagicMock()
    mock_audio_config = MagicMock()
    mock_translator = MagicMock()
    mock_result = MagicMock()
    mock_result.reason = mock_sdk.ResultReason.TranslatedSpeech
    mock_result.text = "你好"
    mock_result.translations = {"en": "Hello"}
    mock_translator.recognize_once.return_value = mock_result

    mock_sdk.translation.SpeechTranslationConfig.from_subscription.return_value = mock_config
    mock_sdk.audio.AudioConfig.return_value = mock_audio_config
    mock_sdk.translation.TranslationRecognizer.return_value = mock_translator
    mock_sdk.ResultReason.TranslatedSpeech = "TRANSLATED"
    mock_result.reason = "TRANSLATED"

    adapter = AzureSpeechS2T()
    result = adapter.translate(Path("/tmp/fake.wav"), "zh", "en")
    assert result.text == "Hello"
    assert result.transcript_source_lang == "你好"
