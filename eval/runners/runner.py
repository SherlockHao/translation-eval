"""评测执行器。Phase 0 单线程实现；Phase 1+ 加并行 / 断点续跑。"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from eval.data.loaders import EvalSample
from eval.runners.result_store import ResultRecord, ResultStore
from models.adapters.base import BaseAdapter


log = logging.getLogger(__name__)


class EvaluationRunner:
    def __init__(self, store: ResultStore):
        self._store = store

    def run(
        self,
        samples: list[EvalSample],
        adapter: BaseAdapter,
        modality: str,
        run_id: str,
    ) -> str:
        started_at = datetime.now(timezone.utc)
        for sample in samples:
            try:
                result = self._call_adapter(adapter, sample, modality)
                # Use vars() lookups for optional fields so absent attributes
                # default to None rather than auto-generated values (e.g. MagicMock).
                fields = vars(result) if hasattr(result, "__dict__") else {}
                audio_path = fields.get("audio_path")
                transcript = fields.get("transcript_source_lang")
                rec = ResultRecord(
                    run_id=run_id,
                    sample_id=sample.id,
                    model_name=adapter.name,
                    modality=modality,
                    source_lang=sample.source_lang,
                    target_lang=sample.target_lang,
                    source_text=sample.source_text,
                    reference_text=sample.reference_text,
                    hypothesis_text=getattr(result, "text", None) or getattr(result, "text_intermediate", None),
                    source_audio=str(sample.source_audio) if sample.source_audio else None,
                    reference_audio=str(sample.reference_audio) if sample.reference_audio else None,
                    hypothesis_audio=str(audio_path) if audio_path else None,
                    transcript_source_lang=transcript,
                    latency_ms=getattr(result, "latency_ms", 0.0),
                    model_version=getattr(result, "model_version", ""),
                    cost_usd=getattr(result, "cost_usd", None),
                    run_started_at=started_at,
                    metadata=getattr(result, "metadata", {}),
                )
                self._store.insert(rec)
            except Exception as exc:
                log.exception("Sample %s failed", sample.id)
                rec = ResultRecord(
                    run_id=run_id,
                    sample_id=sample.id,
                    model_name=adapter.name,
                    modality=modality,
                    source_lang=sample.source_lang,
                    target_lang=sample.target_lang,
                    source_text=sample.source_text,
                    reference_text=sample.reference_text,
                    hypothesis_text=None,
                    latency_ms=0.0,
                    model_version="",
                    cost_usd=None,
                    run_started_at=started_at,
                    metadata={"error": str(exc), "error_type": type(exc).__name__},
                )
                self._store.insert(rec)
        return run_id

    def _call_adapter(self, adapter, sample: EvalSample, modality: str):
        if modality == "t2t":
            return adapter.translate(sample.source_text, sample.source_lang, sample.target_lang)
        elif modality in ("s2t", "s2s"):
            return adapter.translate(sample.source_audio, sample.source_lang, sample.target_lang)
        else:
            raise ValueError(f"Unknown modality: {modality}")
