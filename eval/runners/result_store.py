"""DuckDB 结果存储。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import duckdb


@dataclass
class ResultRecord:
    run_id: str
    sample_id: str
    model_name: str
    modality: str
    source_lang: str
    target_lang: str
    source_text: str | None
    reference_text: str | None
    hypothesis_text: str | None
    latency_ms: float
    model_version: str
    cost_usd: float | None
    run_started_at: datetime
    source_audio: str | None = None
    reference_audio: str | None = None
    hypothesis_audio: str | None = None
    transcript_source_lang: str | None = None
    metadata: dict = field(default_factory=dict)


SCHEMA = """
CREATE TABLE IF NOT EXISTS results (
    run_id              VARCHAR,
    sample_id           VARCHAR,
    model_name          VARCHAR,
    modality            VARCHAR,
    source_lang         VARCHAR,
    target_lang         VARCHAR,
    source_text         VARCHAR,
    reference_text      VARCHAR,
    hypothesis_text     VARCHAR,
    source_audio        VARCHAR,
    reference_audio     VARCHAR,
    hypothesis_audio    VARCHAR,
    transcript_source_lang VARCHAR,
    latency_ms          DOUBLE,
    model_version       VARCHAR,
    cost_usd            DOUBLE,
    run_started_at      TIMESTAMP,
    metadata_json       VARCHAR
);
CREATE INDEX IF NOT EXISTS idx_results_run ON results(run_id);
CREATE INDEX IF NOT EXISTS idx_results_model ON results(model_name);
"""


class ResultStore:
    def __init__(self, path: str | Path):
        self._path = str(path)
        self._con = duckdb.connect(self._path)
        self.create_schema()

    def create_schema(self) -> None:
        self._con.execute(SCHEMA)

    def insert(self, rec: ResultRecord) -> None:
        self._con.execute(
            """INSERT INTO results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            [
                rec.run_id, rec.sample_id, rec.model_name, rec.modality,
                rec.source_lang, rec.target_lang,
                rec.source_text, rec.reference_text, rec.hypothesis_text,
                rec.source_audio, rec.reference_audio, rec.hypothesis_audio,
                rec.transcript_source_lang,
                rec.latency_ms, rec.model_version, rec.cost_usd,
                rec.run_started_at, json.dumps(rec.metadata, default=str),
            ],
        )

    def count(self) -> int:
        return self._con.execute("SELECT COUNT(*) FROM results").fetchone()[0]

    def fetch_by_run(self, run_id: str) -> list[dict]:
        rows = self._con.execute(
            "SELECT * FROM results WHERE run_id = ?", [run_id]
        ).fetchall()
        cols = [d[0] for d in self._con.description]
        return [dict(zip(cols, r)) for r in rows]
