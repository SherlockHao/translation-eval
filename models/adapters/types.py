"""适配器共享类型定义。"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Modality(str, Enum):
    T2T = "t2t"
    S2T = "s2t"
    S2S = "s2s"


@dataclass
class T2TResult:
    """文本→文本翻译结果。"""
    text: str
    latency_ms: float
    model_version: str
    cost_usd: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class S2TSegment:
    """语音转写中的一段。"""
    start_sec: float
    end_sec: float
    text: str
    speaker: str | None = None


@dataclass
class S2TResult:
    """语音→文本翻译结果。"""
    text: str  # 整体翻译后的文本
    latency_ms: float
    model_version: str
    segments: list[S2TSegment] = field(default_factory=list)
    transcript_source_lang: str | None = None  # 源语转写文本（如有）
    cost_usd: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class S2SResult:
    """语音→语音翻译结果。

    错误约定：合成失败时 audio_path 为 None。下游代码应先检查
    metadata.get("error") 或 audio_path is not None 而非 audio_path.exists()。
    """
    audio_path: Path | None  # 输出语音文件；失败时为 None
    text_intermediate: str | None  # 中间文本（cascaded 一般有；端到端可能没有）
    latency_ms: float
    model_version: str
    cost_usd: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
