"""Google Gemini t2t 测试（mock）。"""
from unittest.mock import MagicMock, patch

from models.adapters.google_t2t import GoogleGeminiT2T
from models.adapters.types import Modality


def test_attributes():
    adapter = GoogleGeminiT2T(model="gemini-2.0-pro-exp")
    assert adapter.modality == Modality.T2T
    assert "gemini" in adapter.name.lower()


@patch("models.adapters.google_t2t.genai")
def test_translate(mock_genai):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.text = "Hello"
    mock_response.usage_metadata = MagicMock(
        prompt_token_count=10, candidates_token_count=5
    )
    mock_client.models.generate_content.return_value = mock_response
    mock_genai.Client.return_value = mock_client

    adapter = GoogleGeminiT2T(model="gemini-2.0-pro-exp")
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "Hello"
    assert result.model_version == "gemini-2.0-pro-exp"
