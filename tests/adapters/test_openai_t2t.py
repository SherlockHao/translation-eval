"""OpenAI t2t 适配器测试（mock 外部调用）。"""
from unittest.mock import MagicMock, patch

import pytest

from models.adapters.openai_t2t import OpenAIT2T
from models.adapters.types import Modality


def test_openai_t2t_attributes():
    adapter = OpenAIT2T(model="gpt-4o")
    assert adapter.name == "openai/gpt-4o"
    assert adapter.modality == Modality.T2T


@patch("models.adapters.openai_t2t.OpenAI")
def test_openai_t2t_translate(mock_openai_cls):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Hello"))]
    mock_response.model = "gpt-4o-2024-08-06"
    mock_response.usage = MagicMock(prompt_tokens=10, completion_tokens=5)
    mock_client.chat.completions.create.return_value = mock_response
    mock_openai_cls.return_value = mock_client

    adapter = OpenAIT2T(model="gpt-4o")
    result = adapter.translate("你好", "zh", "en")

    assert result.text == "Hello"
    assert result.model_version == "gpt-4o-2024-08-06"
    assert result.latency_ms > 0
    assert result.metadata["prompt_tokens"] == 10


@patch("models.adapters.openai_t2t.OpenAI")
def test_openai_t2t_health_check(mock_openai_cls):
    mock_client = MagicMock()
    mock_openai_cls.return_value = mock_client
    adapter = OpenAIT2T(model="gpt-4o")
    assert adapter.health_check() is True
