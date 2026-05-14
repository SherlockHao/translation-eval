"""Whisper API s2t 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

from models.adapters.openai_s2t import WhisperAPIS2T
from models.adapters.types import Modality


def test_attributes():
    adapter = WhisperAPIS2T(model="whisper-1")
    assert adapter.modality == Modality.S2T


@patch("models.adapters.openai_s2t.OpenAI")
@patch("builtins.open", new_callable=mock_open, read_data=b"fake-audio-bytes")
def test_translate(mock_file, mock_openai_cls):
    mock_client = MagicMock()
    transcribe_resp = MagicMock()
    transcribe_resp.text = "你好"  # 源语转写
    mock_client.audio.transcriptions.create.return_value = transcribe_resp

    chat_resp = MagicMock()
    chat_resp.choices = [MagicMock(message=MagicMock(content="Hello"))]
    chat_resp.model = "gpt-4o-2024-08-06"
    chat_resp.usage = MagicMock(prompt_tokens=10, completion_tokens=5)
    mock_client.chat.completions.create.return_value = chat_resp

    mock_openai_cls.return_value = mock_client

    adapter = WhisperAPIS2T(model="whisper-1", mt_model="gpt-4o")
    result = adapter.translate(Path("/tmp/fake.wav"), "zh", "en")
    assert result.text == "Hello"
    assert result.transcript_source_lang == "你好"
