"""Google STT + Gemini s2t 测试（mock）。"""
from pathlib import Path
from unittest.mock import MagicMock, mock_open, patch

from models.adapters.google_s2t import GoogleSTTS2T
from models.adapters.types import Modality


def test_attributes():
    adapter = GoogleSTTS2T()
    assert adapter.modality == Modality.S2T


@patch("models.adapters.google_s2t.genai")
@patch("models.adapters.google_s2t.speech")
@patch("builtins.open", new_callable=mock_open, read_data=b"fake")
def test_translate(mock_file, mock_speech, mock_genai):
    stt_client = MagicMock()
    stt_response = MagicMock()
    result_obj = MagicMock()
    alt = MagicMock()
    alt.transcript = "你好"
    result_obj.alternatives = [alt]
    stt_response.results = [result_obj]
    stt_client.recognize.return_value = stt_response
    mock_speech.SpeechClient.return_value = stt_client

    gen_client = MagicMock()
    gen_resp = MagicMock()
    gen_resp.text = "Hello"
    gen_client.models.generate_content.return_value = gen_resp
    mock_genai.Client.return_value = gen_client

    adapter = GoogleSTTS2T()
    result = adapter.translate(Path("/tmp/fake.wav"), "zh", "en")
    assert result.text == "Hello"
    assert result.transcript_source_lang == "你好"
