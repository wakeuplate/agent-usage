"""Sanitized UsageTray snapshot adapter."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent_usage_store import snapshot_id


def default_history_path() -> Path:
    appdata = Path(__import__("os").environ.get("APPDATA", ""))
    return appdata / "UsageTray" / "snapshots.jsonl"


def flatten_snapshot(snapshot: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    captured_at = snapshot.get("captured_at")
    schema_version = snapshot.get("schema_version")
    agents = snapshot.get("agents")
    if not isinstance(captured_at, str) or not isinstance(agents, dict):
        return rows
    for provider, agent in agents.items():
        if not isinstance(agent, dict):
            continue
        windows = agent.get("windows")
        if not isinstance(windows, dict):
            continue
        for window_name, window in windows.items():
            if not isinstance(window, dict):
                continue
            rows.append(
                {
                    "snapshot_id": snapshot_id(
                        {"captured_at": captured_at, "window": window},
                        str(provider),
                        str(window_name),
                    ),
                    "captured_at": captured_at,
                    "provider": str(provider),
                    "source": agent.get("source") or "usage_tray_snapshot",
                    "window_name": str(window_name),
                    "available": window.get("available", agent.get("available")),
                    "used_percent": window.get("used_percent"),
                    "remaining_percent": window.get("remaining_percent"),
                    "reset_at": window.get("reset_at"),
                    "window_duration_mins": window.get("window_duration_mins"),
                    "error_code": (agent.get("error") or {}).get("code") if isinstance(agent.get("error"), dict) else window.get("error_code"),
                    "schema_version": schema_version,
                }
            )
    return rows


def read_snapshot_lines(path: Path, start_offset: int = 0) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    final_offset = start_offset
    complete_lines = 0
    partial_line = False
    with path.open("rb") as handle:
        handle.seek(start_offset)
        while True:
            raw = handle.readline()
            if not raw:
                break
            end_offset = handle.tell()
            if not raw.endswith((b"\n", b"\r")):
                partial_line = True
                break
            final_offset = end_offset
            complete_lines += 1
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue
            if isinstance(payload, dict):
                rows.extend(flatten_snapshot(payload))
    return {"rows": rows, "final_offset": final_offset, "complete_lines": complete_lines, "partial_line": partial_line}
