"""Anthropic t2t 适配器测试（mock）。"""
from unittest.mock import MagicMock, patch

from models.adapters.anthropic_t2t import AnthropicT2T
from models.adapters.types import Modality


def test_anthropic_attributes():
    adapter = AnthropicT2T(model="claude-3-7-sonnet-20250219")
    assert "claude" in adapter.name.lower()
    assert adapter.modality == Modality.T2T


@patch("models.adapters.anthropic_t2t.Anthropic")
def test_anthropic_translate(mock_anthropic_cls):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Hello")]
    mock_response.model = "claude-3-7-sonnet-20250219"
    mock_response.usage = MagicMock(input_tokens=10, output_tokens=5)
    mock_client.messages.create.return_value = mock_response
    mock_anthropic_cls.return_value = mock_client

    adapter = AnthropicT2T(model="claude-3-7-sonnet-20250219")
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "Hello"
    assert result.model_version == "claude-3-7-sonnet-20250219"
    assert result.metadata["input_tokens"] == 10
