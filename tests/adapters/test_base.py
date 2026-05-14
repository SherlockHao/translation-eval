"""验证适配器基类的接口契约。"""
import pytest

from models.adapters.base import T2TAdapter, S2TAdapter, S2SAdapter
from models.adapters.types import Modality, T2TResult


class DummyT2T(T2TAdapter):
    name = "dummy"
    model_version = "v0"

    def translate(self, text, src, tgt):
        return T2TResult(text=f"[{tgt}]{text}", latency_ms=1.0, model_version=self.model_version)

    def health_check(self):
        return True


def test_t2t_adapter_modality():
    adapter = DummyT2T()
    assert adapter.modality == Modality.T2T


def test_t2t_adapter_translate_returns_result():
    adapter = DummyT2T()
    result = adapter.translate("你好", "zh", "en")
    assert result.text == "[en]你好"
    assert result.latency_ms == 1.0
    assert result.model_version == "v0"


def test_t2t_adapter_health_check():
    adapter = DummyT2T()
    assert adapter.health_check() is True


def test_cannot_instantiate_abstract_t2t():
    with pytest.raises(TypeError):
        T2TAdapter()  # 抽象类不能实例化
