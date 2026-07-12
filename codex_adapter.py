"""Codex session JSONL adapter for Agent Usage."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


def _int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _session_id(record: dict[str, Any], fallback: str) -> str:
    payload = record.get("payload")
    if isinstance(payload, dict):
        for key in ("id", "session_id", "sessionId"):
            value = payload.get(key)
            if isinstance(value, str) and value:
                return value
    for key in ("session_id", "sessionId"):
        value = record.get(key)
        if isinstance(value, str) and value:
            return value
    return fallback


def _model_from_record(record: dict[str, Any]) -> str | None:
    payload = record.get("payload")
    if isinstance(payload, dict):
        settings = payload.get("thread_settings")
        if isinstance(settings, dict) and isinstance(settings.get("model"), str):
            return settings["model"]
        model = payload.get("model")
        if isinstance(model, str) and model:
            return model
        item = payload.get("item")
        if isinstance(item, dict) and isinstance(item.get("model"), str):
            return item["model"]
    model = record.get("model")
    return model if isinstance(model, str) and model else None


def _project_from_cwd(cwd: Any) -> str:
    """Return a stable, privacy-preserving project label from a working dir."""
    if not isinstance(cwd, str) or not cwd.strip():
        return "unknown"
    parts = [part for part in re.split(r"[\\/]+", cwd.strip()) if part and part not in {".", ".."}]
    if not parts:
        return "unknown"
    # Match Claude's compact project convention: the final two path components.
    return "/".join(parts[-2:]) if len(parts) >= 2 else parts[-1]


def _usage(record: dict[str, Any]) -> dict[str, Any] | None:
    payload = record.get("payload")
    if not isinstance(payload, dict):
        return None
    info = payload.get("info")
    if not isinstance(info, dict):
        return None
    usage = info.get("last_token_usage")
    return usage if isinstance(usage, dict) else None


def parse_codex_jsonl_file(path: Path, start_offset: int = 0) -> dict[str, Any]:
    """Parse complete lines from ``start_offset`` and preserve partial tails."""
    fallback_session = path.stem
    turns: list[dict[str, Any]] = []
    diagnostics = {"unknown_events": 0, "malformed_lines": 0, "partial_line": False}
    current_session = fallback_session
    current_project = "unknown"
    current_model: str | None = None
    final_offset = start_offset
    complete_lines = 0

    with path.open("rb") as handle:
        handle.seek(start_offset)
        while True:
            raw = handle.readline()
            if not raw:
                break
            end_offset = handle.tell()
            if not raw.endswith((b"\n", b"\r")):
                diagnostics["partial_line"] = True
                break
            final_offset = end_offset
            complete_lines += 1
            try:
                record = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                diagnostics["malformed_lines"] += 1
                continue
            if not isinstance(record, dict):
                diagnostics["unknown_events"] += 1
                continue

            payload = record.get("payload")
            payload_type = payload.get("type") if isinstance(payload, dict) else None
            rtype = payload_type or record.get("type")
            if rtype == "session_meta":
                current_session = _session_id(record, fallback_session)
                meta = payload if isinstance(payload, dict) else {}
                current_project = _project_from_cwd(meta.get("cwd"))
                continue
            if rtype == "thread_settings_applied":
                current_model = _model_from_record(record) or current_model
                continue
            if rtype == "turn_context":
                current_model = _model_from_record(record) or current_model
                continue
            if rtype == "response_item":
                current_model = _model_from_record(record) or current_model
                continue
            if rtype != "token_count":
                diagnostics["unknown_events"] += 1
                continue

            usage = _usage(record)
            if usage is None:
                diagnostics["unknown_events"] += 1
                continue
            payload = record.get("payload") if isinstance(record.get("payload"), dict) else {}
            info = payload.get("info") if isinstance(payload.get("info"), dict) else {}
            event_id = record.get("event_id") or info.get("event_id")
            if not isinstance(event_id, str) or not event_id:
                event_id = hashlib.sha256(raw.rstrip()).hexdigest()
            model = _model_from_record(record) or current_model
            model_source = "event" if _model_from_record(record) else ("thread_settings" if model else "unknown")
            turns.append(
                {
                    "event_id": event_id,
                    "session_id": current_session,
                    "project": current_project,
                    "timestamp": record.get("timestamp") or info.get("timestamp") or "",
                    "model": model or "unknown",
                    "input_tokens": _int(usage.get("input_tokens")),
                    "cached_input_tokens": _int(usage.get("cached_input_tokens")),
                    "output_tokens": _int(usage.get("output_tokens")),
                    "reasoning_output_tokens": _int(usage.get("reasoning_output_tokens")),
                    "total_tokens": _int(usage.get("total_tokens")),
                    "model_source": model_source,
                }
            )

    return {
        "turns": turns,
        "final_offset": final_offset,
        "complete_lines": complete_lines,
        "diagnostics": diagnostics,
    }
