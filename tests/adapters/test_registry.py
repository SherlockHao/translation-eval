"""验证 registry 加载与 adapter 动态实例化。"""
from pathlib import Path

import pytest

from models.registry import ModelRegistry, ModelSpec


REGISTRY_PATH = Path(__file__).parent.parent.parent / "models" / "registry.yaml"


def test_load_registry():
    registry = ModelRegistry.load(REGISTRY_PATH)
    assert len(registry.all()) >= 9  # 至少 4+3+2


def test_lookup_by_name():
    registry = ModelRegistry.load(REGISTRY_PATH)
    spec = registry.get("gpt-4o")
    assert spec.name == "gpt-4o"
    assert spec.modality == "t2t"
    assert spec.vendor == "openai"


def test_filter_by_modality():
    registry = ModelRegistry.load(REGISTRY_PATH)
    t2t = registry.filter(modality="t2t")
    assert len(t2t) == 4
    s2t = registry.filter(modality="s2t")
    assert len(s2t) == 3
    s2s = registry.filter(modality="s2s")
    assert len(s2s) == 2


def test_filter_by_tier():
    registry = ModelRegistry.load(REGISTRY_PATH)
    tier_a = registry.filter(tier="A")
    assert len(tier_a) == 9  # Phase 0 所有都是 Tier A


def test_unknown_model_raises():
    registry = ModelRegistry.load(REGISTRY_PATH)
    with pytest.raises(KeyError):
        registry.get("nonexistent-model")


def test_instantiate_synthetic_spec():
    """通过 ModelSpec.instantiate() 动态加载 DummyT2T 验证整条 import 路径。"""
    spec = ModelSpec(
        name="dummy",
        adapter="tests.adapters.conftest:DummyT2T",
        modality="t2t",
        vendor="dummy",
        tier="A",
        open_source=False,
        config={},
    )
    adapter = spec.instantiate()
    assert adapter.name == "dummy"
    assert adapter.health_check() is True


def test_instantiate_unknown_module_raises():
    spec = ModelSpec(
        name="ghost",
        adapter="nonexistent.module:Ghost",
        modality="t2t",
        vendor="x",
        tier="A",
        open_source=False,
        config={},
    )
    with pytest.raises(ModuleNotFoundError):
        spec.instantiate()


def test_instantiate_unknown_class_raises():
    spec = ModelSpec(
        name="ghost",
        adapter="models.adapters.base:NotAClass",
        modality="t2t",
        vendor="x",
        tier="A",
        open_source=False,
        config={},
    )
    with pytest.raises(AttributeError):
        spec.instantiate()
