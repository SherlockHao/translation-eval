"""Adapter 测试公用 fixtures。"""
import pytest

from models.adapters.base import T2TAdapter
from models.adapters.types import T2TResult


class DummyT2T(T2TAdapter):
    """测试用最简 t2t 适配器；不调用真实 API。"""
    name = "dummy"
    model_version = "v0"

    def translate(self, text, src, tgt):
        return T2TResult(
            text=f"[{tgt}]{text}",
            latency_ms=1.0,
            model_version=self.model_version,
        )

    def health_check(self):
        return True


@pytest.fixture
def dummy_t2t():
    return DummyT2T()
