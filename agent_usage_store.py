"""Shared storage helpers for Agent Usage extensions.

The upstream project keeps its Claude tables intact.  These tables are owned by
Agent Usage and live in the same independent SQLite database.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


def default_db_path() -> Path:
    """Return the Agent Usage database path, never the upstream ~/.claude DB."""
    override = os.environ.get("AGENT_USAGE_DB")
    if override:
        return Path(override)
    local_app_data = os.environ.get("LOCALAPPDATA")
    root = Path(local_app_data) if local_app_data else Path.home() / ".local" / "share"
    return root / "AgentUsage" / "usage.db"


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def init_agent_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS codex_turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_path TEXT NOT NULL,
            event_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            project_name TEXT NOT NULL DEFAULT 'unknown',
            timestamp TEXT,
            model TEXT,
            input_tokens INTEGER NOT NULL DEFAULT 0,
            cached_input_tokens INTEGER NOT NULL DEFAULT 0,
            output_tokens INTEGER NOT NULL DEFAULT 0,
            reasoning_output_tokens INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            model_source TEXT,
            UNIQUE(source_path, event_id)
        );

        CREATE TABLE IF NOT EXISTS quota_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            snapshot_id TEXT NOT NULL UNIQUE,
            captured_at TEXT NOT NULL,
            provider TEXT NOT NULL,
            source TEXT,
            window_name TEXT NOT NULL,
            available INTEGER,
            used_percent REAL,
            remaining_percent REAL,
            reset_at TEXT,
            window_duration_mins INTEGER,
            error_code TEXT,
            schema_version TEXT
        );

        CREATE TABLE IF NOT EXISTS ingestion_files (
            source_kind TEXT NOT NULL,
            path TEXT NOT NULL,
            file_size INTEGER NOT NULL DEFAULT 0,
            mtime REAL NOT NULL DEFAULT 0,
            offset INTEGER NOT NULL DEFAULT 0,
            prefix_hash TEXT,
            last_status TEXT,
            updated_at TEXT NOT NULL,
            PRIMARY KEY(source_kind, path)
        );

        CREATE TABLE IF NOT EXISTS agent_schema_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_codex_turns_timestamp ON codex_turns(timestamp);
        CREATE INDEX IF NOT EXISTS idx_codex_turns_model ON codex_turns(model);
        CREATE INDEX IF NOT EXISTS idx_codex_turns_session ON codex_turns(session_id);
        CREATE INDEX IF NOT EXISTS idx_quota_snapshots_captured ON quota_snapshots(captured_at);
        CREATE INDEX IF NOT EXISTS idx_quota_snapshots_provider ON quota_snapshots(provider);
        """
    )
    columns = {row[1] for row in conn.execute("PRAGMA table_info(codex_turns)")}
    if "project_name" not in columns:
        conn.execute("ALTER TABLE codex_turns ADD COLUMN project_name TEXT NOT NULL DEFAULT 'unknown'")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_codex_turns_project ON codex_turns(project_name)")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.commit()


def file_prefix_hash(path: Path, size: int = 4096) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        digest.update(handle.read(size))
    return digest.hexdigest()


def get_ingestion_state(conn: sqlite3.Connection, source_kind: str, path: Path):
    return conn.execute(
        "SELECT * FROM ingestion_files WHERE source_kind = ? AND path = ?",
        (source_kind, str(path)),
    ).fetchone()


def save_ingestion_state(
    conn: sqlite3.Connection,
    source_kind: str,
    path: Path,
    file_size: int,
    mtime: float,
    offset: int,
    prefix_hash: str,
    last_status: str,
) -> None:
    conn.execute(
        """
        INSERT INTO ingestion_files
            (source_kind, path, file_size, mtime, offset, prefix_hash, last_status, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(source_kind, path) DO UPDATE SET
            file_size = excluded.file_size,
            mtime = excluded.mtime,
            offset = excluded.offset,
            prefix_hash = excluded.prefix_hash,
            last_status = excluded.last_status,
            updated_at = excluded.updated_at
        """,
        (source_kind, str(path), file_size, mtime, offset, prefix_hash, last_status, now_utc()),
    )


def snapshot_id(payload: dict[str, Any], provider: str, window_name: str) -> str:
    stable = json.dumps(
        {"provider": provider, "window_name": window_name, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(stable).hexdigest()


def insert_quota_rows(conn: sqlite3.Connection, rows: Iterable[dict[str, Any]]) -> int:
    inserted = 0
    for row in rows:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO quota_snapshots
                (snapshot_id, captured_at, provider, source, window_name, available,
                 used_percent, remaining_percent, reset_at, window_duration_mins,
                 error_code, schema_version)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["snapshot_id"], row["captured_at"], row["provider"], row.get("source"),
                row["window_name"], row.get("available"), row.get("used_percent"),
                row.get("remaining_percent"), row.get("reset_at"), row.get("window_duration_mins"),
                row.get("error_code"), row.get("schema_version"),
            ),
        )
        inserted += cursor.rowcount
    return inserted
