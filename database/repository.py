from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from domain.models import AnalysisResult

DEFAULT_DATABASE_PATH = Path("data/runtime/agent_history.sqlite3")


class AnalysisRepository:
    def __init__(self, database_path: str | Path = DEFAULT_DATABASE_PATH) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def save(self, result: AnalysisResult) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO analysis_runs (
                    run_id, created_at, campaign_id, campaign_name, decision, payload
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    result.run_id,
                    result.created_at.isoformat(),
                    result.campaign.campaign_id,
                    result.campaign.campaign_name,
                    result.recommendation.decision,
                    result.model_dump_json(),
                ),
            )

    def list_recent(self, limit: int = 20) -> list[AnalysisResult]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM analysis_runs ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [AnalysisResult.model_validate_json(row[0]) for row in rows]

    def count(self) -> int:
        with self._connect() as connection:
            row = connection.execute("SELECT COUNT(*) FROM analysis_runs").fetchone()
        return int(row[0]) if row else 0

    def export_json(self, limit: int = 100) -> str:
        records = [result.model_dump(mode="json") for result in self.list_recent(limit)]
        return json.dumps(records, indent=2)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database_path)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS analysis_runs (
                    run_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    campaign_id TEXT NOT NULL,
                    campaign_name TEXT NOT NULL,
                    decision TEXT NOT NULL,
                    payload TEXT NOT NULL
                )
                """
            )
