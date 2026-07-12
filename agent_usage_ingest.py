"""Incremental ingestion for Codex sessions and UsageTray history."""

from __future__ import annotations

import glob
import os
import sqlite3
from pathlib import Path
from typing import Any

from agent_usage_store import (
    file_prefix_hash,
    get_ingestion_state,
    insert_quota_rows,
    save_ingestion_state,
)
from codex_adapter import parse_codex_jsonl_file
from quota_adapter import default_history_path, read_snapshot_lines


CODEX_ADAPTER_VERSION = "3"


def _start_offset(conn: sqlite3.Connection, kind: str, path: Path) -> tuple[int, str]:
    state = get_ingestion_state(conn, kind, path)
    current_size = path.stat().st_size
    prefix = file_prefix_hash(path)
    if state is None:
        return 0, prefix
    if current_size < state["file_size"] or prefix != state["prefix_hash"]:
        return 0, prefix
    return min(int(state["offset"]), current_size), prefix


def ingest_codex_directory(
    conn: sqlite3.Connection,
    sessions_dir: Path,
    verbose: bool = False,
) -> dict[str, int]:
    version_row = conn.execute(
        "SELECT value FROM agent_schema_meta WHERE key = 'codex_adapter_version'"
    ).fetchone()
    if version_row is None or version_row[0] != CODEX_ADAPTER_VERSION:
        # A previous build may have marked files processed before it understood
        # the real event_msg/payload.type shape. Reset only Codex offsets; never
        # delete parsed turns or any Claude/quota history.
        conn.execute("DELETE FROM ingestion_files WHERE source_kind = 'codex'")
        conn.execute(
            "INSERT OR REPLACE INTO agent_schema_meta(key, value) VALUES('codex_adapter_version', ?)",
            (CODEX_ADAPTER_VERSION,),
        )
        conn.commit()
    files = sorted(Path(p) for p in glob.glob(str(sessions_dir / "**" / "*.jsonl"), recursive=True))
    inserted = 0
    updated = 0
    skipped = 0
    diagnostics = 0
    for path in files:
        try:
            offset, prefix = _start_offset(conn, "codex", path)
            parsed = parse_codex_jsonl_file(path, offset)
            rows = parsed["turns"]
            for row in rows:
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO codex_turns
                        (source_path, event_id, session_id, project_name, timestamp, model,
                         input_tokens, cached_input_tokens, output_tokens,
                         reasoning_output_tokens, total_tokens, model_source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(path), row["event_id"], row["session_id"], row.get("project", "unknown"), row["timestamp"], row["model"],
                        row["input_tokens"], row["cached_input_tokens"], row["output_tokens"],
                        row["reasoning_output_tokens"], row["total_tokens"], row["model_source"],
                    ),
                )
                inserted += cursor.rowcount
                if row.get("project") and row["project"] != "unknown":
                    conn.execute(
                        """
                        UPDATE codex_turns SET project_name = ?
                        WHERE source_path = ? AND event_id = ? AND (project_name IS NULL OR project_name = 'unknown')
                        """,
                        (row["project"], str(path), row["event_id"]),
                    )
            current_size = path.stat().st_size
            save_ingestion_state(
                conn,
                "codex",
                path,
                current_size,
                path.stat().st_mtime,
                parsed["final_offset"],
                prefix,
                "partial" if parsed["diagnostics"]["partial_line"] else "ok",
            )
            conn.commit()
            if parsed["final_offset"] > offset:
                updated += 1
            else:
                skipped += 1
            diagnostics += parsed["diagnostics"]["unknown_events"] + parsed["diagnostics"]["malformed_lines"]
            if verbose and rows:
                print(f"  [CODEX] {path}: {len(rows)} event(s)")
        except OSError:
            continue
    return {"files": len(files), "inserted": inserted, "updated": updated, "skipped": skipped, "diagnostics": diagnostics}


def ingest_usage_tray_history(
    conn: sqlite3.Connection,
    history_path: Path | None = None,
    verbose: bool = False,
) -> dict[str, int]:
    path = history_path or default_history_path()
    if not path.is_file():
        return {"files": 0, "inserted": 0, "updated": 0, "skipped": 0, "diagnostics": 0}
    try:
        offset, prefix = _start_offset(conn, "usage_tray", path)
        parsed = read_snapshot_lines(path, offset)
        inserted = insert_quota_rows(conn, parsed["rows"])
        current_size = path.stat().st_size
        save_ingestion_state(
            conn,
            "usage_tray",
            path,
            current_size,
            path.stat().st_mtime,
            parsed["final_offset"],
            prefix,
            "partial" if parsed["partial_line"] else "ok",
        )
        conn.commit()
        if verbose and inserted:
            print(f"  [QUOTA] {path}: {inserted} snapshot row(s)")
        return {
            "files": 1,
            "inserted": inserted,
            "updated": 1 if parsed["final_offset"] > offset else 0,
            "skipped": 0 if parsed["final_offset"] > offset else 1,
            "diagnostics": 0,
        }
    except (OSError, ValueError):
        return {"files": 1, "inserted": 0, "updated": 0, "skipped": 0, "diagnostics": 1}


def ingest_local_sources(
    conn: sqlite3.Connection,
    codex_dir: Path | None = None,
    usage_tray_path: Path | None = None,
    verbose: bool = False,
) -> dict[str, Any]:
    codex_root = codex_dir or (Path.home() / ".codex" / "sessions")
    codex = ingest_codex_directory(conn, codex_root, verbose=verbose) if codex_root.is_dir() else {
        "files": 0, "inserted": 0, "updated": 0, "skipped": 0, "diagnostics": 0,
    }
    quota = ingest_usage_tray_history(conn, usage_tray_path, verbose=verbose)
    return {"codex": codex, "quota": quota}
