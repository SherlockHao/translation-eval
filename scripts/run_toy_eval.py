"""Toy 端到端评测：中→英 GPT-4o 在 FLORES devtest 前 100 条。

用法：
    uv run python scripts/run_toy_eval.py

前置：
    - .env 中已设置 OPENAI_API_KEY
    - 已 uv sync
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from eval.data.loaders import load_flores_devtest
from eval.metrics.automatic import compute_bleu, compute_chrf
from eval.runners.result_store import ResultStore
from eval.runners.runner import EvaluationRunner
from models.adapters.openai_t2t import OpenAIT2T


logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("toy_eval")


def main():
    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        log.error("OPENAI_API_KEY 未设置。请在 .env 中配置后重试。")
        sys.exit(1)

    project_root = Path(__file__).resolve().parent.parent
    db_path = project_root / "outputs" / "results_raw" / "toy.duckdb"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()  # 重跑前清理

    log.info("Loading FLORES zh→en first 100 samples…")
    samples = load_flores_devtest("zh", "en", n=100)
    log.info("Loaded %d samples.", len(samples))

    log.info("Instantiating GPT-4o adapter…")
    adapter = OpenAIT2T(model="gpt-4o")

    log.info("Setting up DuckDB store at %s", db_path)
    store = ResultStore(str(db_path))
    store.create_schema()

    log.info("Running evaluation (single-threaded; expect ~1-2 minutes)…")
    runner = EvaluationRunner(store=store)
    run_id = "toy-zh-en-gpt4o-001"
    runner.run(samples=samples, adapter=adapter, modality="t2t", run_id=run_id)

    rows = store.fetch_by_run(run_id)
    hyps = [r["hypothesis_text"] or "" for r in rows]
    refs = [r["reference_text"] or "" for r in rows]
    bleu = compute_bleu(hyps, refs)
    chrf = compute_chrf(hyps, refs)
    avg_latency = sum(r["latency_ms"] for r in rows) / max(len(rows), 1)
    errors = sum(1 for r in rows if not r["hypothesis_text"])

    log.info("=" * 40)
    log.info("Toy 评测完成 · run_id=%s", run_id)
    log.info("  Samples: %d", len(rows))
    log.info("  Errors:  %d", errors)
    log.info("  BLEU:    %.2f", bleu)
    log.info("  chrF:    %.2f", chrf)
    log.info("  Avg latency: %.0f ms", avg_latency)
    log.info("=" * 40)

    # 写 toy 报告
    report_path = project_root / "outputs" / "results_raw" / "toy_report.md"
    report_path.write_text(
        f"""# Toy Eval Report

**Run ID**: `{run_id}`
**Pipeline**: GPT-4o · zh→en · FLORES-200 devtest first 100

| Metric | Value |
|--------|-------|
| Samples | {len(rows)} |
| Errors  | {errors} |
| BLEU    | {bleu:.2f} |
| chrF    | {chrf:.2f} |
| Avg latency (ms) | {avg_latency:.0f} |

数据：`outputs/results_raw/toy.duckdb`

这份报告由 Phase 0 toy 评测脚本生成，证明端到端流水线（数据加载 → 模型调用 → 结果存储 → 自动指标）打通。
""",
        encoding="utf-8",
    )
    log.info("Report written to %s", report_path)


if __name__ == "__main__":
    main()
