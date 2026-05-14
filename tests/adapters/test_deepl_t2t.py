"""DeepL t2t 测试（mock）。"""
from unittest.mock import MagicMock, patch

from models.adapters.deepl_t2t import DeepLT2T
from models.adapters.types import Modality


def test_attributes():
    adapter = DeepLT2T()
    assert adapter.modality == Modality.T2T
    assert adapter.name == "deepl/v2"


@patch("models.adapters.deepl_t2t.deepl")
def test_translate(mock_deepl_module):
    mock_translator = MagicMock()
    mock_result = MagicMock()
    mock_result.text = "Hello"
    mock_result.detected_source_lang = "ZH"
    mock_translator.translate_text.return_value = mock_result
    mock_deepl_module.Translator.return_value = mock_translator

    adapter = DeepLT2T()
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "Hello"
    assert result.metadata["detected_source_lang"] == "ZH"
