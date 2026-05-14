"""结果存储测试。"""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from eval.runners.result_store import ResultRecord, ResultStore


def test_create_store_in_memory():
    store = ResultStore(":memory:")
    store.create_schema()
    assert store.count() == 0


def test_insert_and_query(tmp_path):
    db = tmp_path / "results.duckdb"
    store = ResultStore(str(db))
    store.create_schema()

    rec = ResultRecord(
        run_id="toy-001",
        sample_id="flores-zh-en-0000",
        model_name="openai/gpt-4o",
        modality="t2t",
        source_lang="zh",
        target_lang="en",
        source_text="你好",
        reference_text="Hello",
        hypothesis_text="Hello.",
        latency_ms=120.5,
        model_version="gpt-4o-2024-08-06",
        cost_usd=None,
        run_started_at=datetime.now(timezone.utc),
        metadata={"prompt_tokens": 10},
    )
    store.insert(rec)
    assert store.count() == 1
    rows = store.fetch_by_run("toy-001")
    assert len(rows) == 1
    assert rows[0]["hypothesis_text"] == "Hello."
