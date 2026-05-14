"""Runner 测试。"""
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock

from eval.data.loaders import EvalSample
from eval.runners.result_store import ResultStore
from eval.runners.runner import EvaluationRunner


def make_sample(idx):
    return EvalSample(
        id=f"sample-{idx}",
        scenario="general",
        modality="t2t",
        source_lang="zh",
        target_lang="en",
        source_text=f"你好{idx}",
        reference_text=f"Hello{idx}",
    )


def test_runner_t2t_happy_path(tmp_path):
    samples = [make_sample(0), make_sample(1)]
    adapter = MagicMock()
    adapter.name = "test/model"
    adapter.modality = MagicMock(value="t2t")
    adapter.translate.side_effect = lambda text, src, tgt: MagicMock(
        text=f"translated-{text}",
        latency_ms=100.0,
        model_version="test-v1",
        cost_usd=0.001,
        metadata={"foo": "bar"},
    )
    db = tmp_path / "results.duckdb"
    store = ResultStore(str(db))
    store.create_schema()

    runner = EvaluationRunner(store=store)
    run_id = runner.run(
        samples=samples,
        adapter=adapter,
        modality="t2t",
        run_id="test-run",
    )
    assert run_id == "test-run"
    rows = store.fetch_by_run("test-run")
    assert len(rows) == 2
    assert rows[0]["hypothesis_text"].startswith("translated-")


def test_runner_isolates_per_sample_failure(tmp_path):
    samples = [make_sample(0), make_sample(1)]
    adapter = MagicMock()
    adapter.name = "test/model"
    adapter.modality = MagicMock(value="t2t")
    def flaky(text, src, tgt):
        if "1" in text:
            raise RuntimeError("boom")
        return MagicMock(text="ok", latency_ms=1.0, model_version="v", cost_usd=None, metadata={})
    adapter.translate.side_effect = flaky

    store = ResultStore(":memory:"); store.create_schema()
    runner = EvaluationRunner(store=store)
    runner.run(samples=samples, adapter=adapter, modality="t2t", run_id="flaky")
    rows = store.fetch_by_run("flaky")
    assert len(rows) == 2
    statuses = sorted(r["hypothesis_text"] for r in rows if r["hypothesis_text"])
    assert "ok" in statuses[0]
