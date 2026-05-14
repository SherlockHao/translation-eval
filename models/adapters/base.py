"""适配器抽象基类。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from .types import Modality, S2SResult, S2TResult, T2TResult


class BaseAdapter(ABC):
    """所有适配器的根。子类必须设置 name / model_version 类属性。"""

    name: str
    model_version: str
    modality: Modality

    @abstractmethod
    def health_check(self) -> bool:
        """简单可达性测试。"""
        ...


class T2TAdapter(BaseAdapter):
    """文本→文本翻译适配器。"""

    modality = Modality.T2T

    @abstractmethod
    def translate(self, text: str, src: str, tgt: str) -> T2TResult:
        """src / tgt 是 ISO-639-1 代码，如 'zh' / 'en' / 'ja'。"""
        ...


class S2TAdapter(BaseAdapter):
    """语音→文本翻译适配器。"""

    modality = Modality.S2T

    @abstractmethod
    def translate(self, audio_path: Path, src: str, tgt: str) -> S2TResult: ...


class S2SAdapter(BaseAdapter):
    """语音→语音翻译适配器。"""

    modality = Modality.S2S

    @abstractmethod
    def translate(self, audio_path: Path, src: str, tgt: str) -> S2SResult: ...
