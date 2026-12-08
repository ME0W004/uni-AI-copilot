"""Thread-safe SQLite repository for document catalogs, telemetry, and user feedback."""

import json
import sqlite3
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class IndexedDocumentRow:
    """Metadata record for an indexed institutional document."""

    document_id: str
    source_id: str
    title: str
    category: str
    source_type: str
    source_url: str
    version: str | None
    sha256: str
    page_count: int
    chunk_count: int
    quality_tier: str
    indexed_at: str


class AppRepository:
    """SQLite (WAL) persistence for document metadata, anonymized query logs, and feedback."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        self.init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path, check_same_thread=False, timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        """Create schema tables if they do not already exist."""
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source_type TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    version TEXT,
                    sha256 TEXT NOT NULL,
                    page_count INTEGER NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    quality_tier TEXT NOT NULL,
                    indexed_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_documents_category
                    ON documents(category);

                CREATE TABLE IF NOT EXISTS query_logs (
                    request_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    category_filter TEXT,
                    model_used TEXT,
                    retrieval_mode TEXT NOT NULL,
                    candidate_count INTEGER NOT NULL,
                    citation_count INTEGER NOT NULL,
                    top_rerank_score REAL,
                    latency_ms REAL NOT NULL,
                    pipeline_trace_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    request_id TEXT NOT NULL,
                    rating TEXT NOT NULL CHECK(rating IN ('helpful', 'not_helpful')),
                    comment TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_feedback_request
                    ON feedback(request_id);
                """
            )
            conn.commit()

    def replace_documents(self, rows: list[IndexedDocumentRow]) -> None:
        """Replace the indexed document catalog atomically."""
        with self._lock, self._connect() as conn:
            conn.execute("DELETE FROM documents")
            conn.executemany(
                """
                INSERT INTO documents (
                    document_id, source_id, title, category, source_type, source_url,
                    version, sha256, page_count, chunk_count, quality_tier, indexed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        r.document_id,
                        r.source_id,
                        r.title,
                        r.category,
                        r.source_type,
                        r.source_url,
                        r.version,
                        r.sha256,
                        r.page_count,
                        r.chunk_count,
                        r.quality_tier,
                        r.indexed_at,
                    )
                    for r in rows
                ],
            )
            conn.commit()

    def upsert_document(self, row: IndexedDocumentRow) -> None:
        """Insert or update a single document catalog entry."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    document_id, source_id, title, category, source_type, source_url,
                    version, sha256, page_count, chunk_count, quality_tier, indexed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(document_id) DO UPDATE SET
                    source_id=excluded.source_id,
                    title=excluded.title,
                    category=excluded.category,
                    source_type=excluded.source_type,
                    source_url=excluded.source_url,
                    version=excluded.version,
                    sha256=excluded.sha256,
                    page_count=excluded.page_count,
                    chunk_count=excluded.chunk_count,
                    quality_tier=excluded.quality_tier,
                    indexed_at=excluded.indexed_at
                """,
                (
                    row.document_id,
                    row.source_id,
                    row.title,
                    row.category,
                    row.source_type,
                    row.source_url,
                    row.version,
                    row.sha256,
                    row.page_count,
                    row.chunk_count,
                    row.quality_tier,
                    row.indexed_at,
                ),
            )
            conn.commit()

    def list_documents(
        self, category: str | None = None, search: str | None = None
    ) -> list[dict[str, Any]]:
        """Return indexed documents filtered optionally by category and search term."""
        sql = "SELECT * FROM documents WHERE 1=1"
        params: list[Any] = []
        if category:
            sql += " AND category = ?"
            params.append(category)
        if search and search.strip():
            term = f"%{search.strip()}%"
            sql += " AND (title LIKE ? OR document_id LIKE ?)"
            params.extend([term, term])
        sql += " ORDER BY category ASC, document_id ASC"
        with self._lock, self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def get_category_counts(self) -> dict[str, int]:
        """Return document counts grouped by category."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT category, COUNT(*) AS cnt FROM documents "
                "GROUP BY category ORDER BY category"
            ).fetchall()
        return {str(row["category"]): int(row["cnt"]) for row in rows}

    def log_query(
        self,
        *,
        request_id: str,
        status: str,
        category_filter: str | None,
        model_used: str | None,
        retrieval_mode: str,
        candidate_count: int,
        citation_count: int,
        top_rerank_score: float | None,
        latency_ms: float,
        pipeline_trace: list[dict[str, Any]],
    ) -> None:
        """Persist anonymized query telemetry without storing user text or PII."""
        created_at = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO query_logs (
                    request_id, created_at, status, category_filter, model_used,
                    retrieval_mode, candidate_count, citation_count, top_rerank_score,
                    latency_ms, pipeline_trace_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request_id,
                    created_at,
                    status,
                    category_filter,
                    model_used,
                    retrieval_mode,
                    candidate_count,
                    citation_count,
                    top_rerank_score,
                    round(latency_ms, 2),
                    json.dumps(pipeline_trace, ensure_ascii=False),
                ),
            )
            conn.commit()

    def save_feedback(self, *, request_id: str, rating: str, comment: str | None = None) -> int:
        """Store user feedback on a specific response."""
        created_at = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO feedback (request_id, rating, comment, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (request_id, rating, comment.strip() if comment else None, created_at),
            )
            conn.commit()
            return int(cursor.lastrowid or 0)

    def get_stats(self) -> dict[str, int]:
        """Return summary counts for readiness and monitoring."""
        with self._lock, self._connect() as conn:
            docs = int(conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0])
            chunks = int(
                conn.execute("SELECT COALESCE(SUM(chunk_count), 0) FROM documents").fetchone()[0]
            )
            queries = int(conn.execute("SELECT COUNT(*) FROM query_logs").fetchone()[0])
            fb = int(conn.execute("SELECT COUNT(*) FROM feedback").fetchone()[0])
        return {
            "documents": docs,
            "chunks": chunks,
            "queries": queries,
            "feedback": fb,
        }

    def is_healthy(self) -> bool:
        """Return True if SQLite accepts a read query."""
        try:
            with self._lock, self._connect() as conn:
                conn.execute("SELECT 1").fetchone()
            return True
        except sqlite3.Error:
            return False
