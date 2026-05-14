"""模型注册表加载与查询。"""
from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from models.adapters.base import BaseAdapter


@dataclass
class ModelSpec:
    name: str
    adapter: str  # "module.path:ClassName"
    modality: str
    vendor: str
    tier: str
    open_source: bool
    config: dict[str, Any]

    def instantiate(self) -> BaseAdapter:
        """动态导入 adapter 类并实例化。"""
        module_path, class_name = self.adapter.split(":")
        module = importlib.import_module(module_path)
        adapter_cls = getattr(module, class_name)
        return adapter_cls(**self.config)


class ModelRegistry:
    def __init__(self, specs: list[ModelSpec]):
        self._specs = specs
        self._by_name = {s.name: s for s in specs}

    @classmethod
    def load(cls, path: Path | str) -> ModelRegistry:
        with open(path) as f:
            raw = yaml.safe_load(f)
        specs: list[ModelSpec] = []
        for modality, items in raw.items():
            for item in items:
                specs.append(ModelSpec(
                    name=item["name"],
                    adapter=item["adapter"],
                    modality=item.get("modality", modality),
                    vendor=item["vendor"],
                    tier=item["tier"],
                    open_source=item.get("open_source", False),
                    config=item.get("config", {}),
                ))
        return cls(specs)

    def all(self) -> list[ModelSpec]:
        return list(self._specs)

    def get(self, name: str) -> ModelSpec:
        if name not in self._by_name:
            raise KeyError(f"Unknown model: {name}")
        return self._by_name[name]

    def filter(
        self,
        modality: str | None = None,
        tier: str | None = None,
        vendor: str | None = None,
        open_source: bool | None = None,
    ) -> list[ModelSpec]:
        result = self._specs
        if modality is not None:
            result = [s for s in result if s.modality == modality]
        if tier is not None:
            result = [s for s in result if s.tier == tier]
        if vendor is not None:
            result = [s for s in result if s.vendor == vendor]
        if open_source is not None:
            result = [s for s in result if s.open_source == open_source]
        return result
