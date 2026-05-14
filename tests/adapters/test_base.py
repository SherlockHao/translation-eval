"""验证适配器基类的接口契约。"""
import pytest

from models.adapters.base import T2TAdapter, S2TAdapter, S2SAdapter
from models.adapters.types import Modality


def test_t2t_adapter_modality(dummy_t2t):
    assert dummy_t2t.modality == Modality.T2T


def test_t2t_adapter_translate_returns_result(dummy_t2t):
    result = dummy_t2t.translate("你好", "zh", "en")
    assert result.text == "[en]你好"
    assert result.latency_ms == 1.0
    assert result.model_version == "v0"


def test_t2t_adapter_health_check(dummy_t2t):
    assert dummy_t2t.health_check() is True


def test_cannot_instantiate_abstract_t2t():
    with pytest.raises(TypeError):
        T2TAdapter()  # 抽象类不能实例化


def test_cannot_instantiate_abstract_s2t():
    with pytest.raises(TypeError):
        S2TAdapter()


def test_cannot_instantiate_abstract_s2s():
    with pytest.raises(TypeError):
        S2SAdapter()
