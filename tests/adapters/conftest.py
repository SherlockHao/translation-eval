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


@pytest.fixture(autouse=True)
def _dummy_vendor_env(monkeypatch):
    """让 adapter __init__ 在测试环境下不需要真实 API key。

    Why: SDK 客户端在构造时立即做凭证校验。即使我们 mock 了 SDK 类，
    test_*_attributes 测试中没有 mock 的代码路径仍会触发凭证校验。
    设置 dummy env 让 __init__ 通过，真实调用仍被 unit test 里的 @patch mock。
    """
    for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GOOGLE_API_KEY", "DEEPL_API_KEY", "AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION"):
        monkeypatch.setenv(k, "test-dummy-key")
