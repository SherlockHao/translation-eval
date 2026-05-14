"""数据加载器测试。"""
from unittest.mock import MagicMock, patch

from eval.data.loaders import EvalSample, load_flores_devtest


def test_eval_sample_basic():
    s = EvalSample(
        id="x", scenario="general", modality="t2t",
        source_lang="zh", target_lang="en",
        source_text="你好", reference_text="Hello",
    )
    assert s.id == "x"


@patch("eval.data.loaders.load_dataset")
def test_load_flores_devtest_zh_en(mock_load):
    fake_data = [
        {"sentence_zho_Hans": "你好", "sentence_eng_Latn": "Hello"},
        {"sentence_zho_Hans": "世界", "sentence_eng_Latn": "World"},
    ]
    mock_load.return_value = fake_data
    samples = load_flores_devtest("zh", "en", n=2)
    assert len(samples) == 2
    assert samples[0].source_text == "你好"
    assert samples[0].reference_text == "Hello"
    assert samples[0].source_lang == "zh"
    assert samples[0].target_lang == "en"
