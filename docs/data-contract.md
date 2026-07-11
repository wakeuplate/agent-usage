# Phase 1 data contract

This document defines the sanitized internal contract before parser implementation. Fixtures under `tests/fixtures/` are synthetic and contain no real account data.

## Codex JSONL

The adapter must treat the following as separate events:

- `session_meta`: authoritative session id for the file.
- `thread_settings_applied`: current thread model.
- response items: optional per-item model override.
- `token_count`: usage at `payload.info.last_token_usage`.

The adapter emits one turn record per token-count event:

```json
{
  "provider": "codex",
  "session_id": "synthetic-session-001",
  "event_id": "synthetic-token-001",
  "timestamp": "2026-07-12T00:00:10Z",
  "model": "gpt-5-codex",
  "input_tokens": 100,
  "cached_input_tokens": 40,
  "output_tokens": 20,
  "reasoning_output_tokens": 8,
  "total_tokens": 120,
  "model_source": "thread_settings"
}
```

Rules:

1. Read `last_token_usage`, never add the cumulative `total_token_usage` from a later event.
2. Carry the latest thread model forward; a response-item model overrides it for that item.
3. Preserve `unknown` when a reliable join is impossible.
4. Keep cached input as a separate metric until fixture evidence establishes its relationship to input.
5. Unknown event types are skipped with a sanitized diagnostic.

## Claude JSONL

The adapter keeps the upstream streaming dedupe invariant: the final record for a given `message.id` owns the final usage tally. Required fields are `sessionId`, `timestamp`, `cwd`, `message.model`, and the four usage counters.

Session title is not part of the default persisted contract. If enabled later, it must be controlled by a setting and pass the privacy mask.

## UsageTray snapshot

Source snapshots use the nested shape:

```text
captured_at
agents.claude.windows.five_hour
agents.claude.windows.weekly
agents.codex.windows.five_hour
agents.codex.windows.weekly
```

The adapter flattens each provider/window into a sanitized row containing `captured_at`, `provider`, `source`, `window_name`, `available`, `used_percent`, `remaining_percent`, `reset_at`, `window_duration_mins`, `error_code`, and `schema_version`.

The default freshness window is five minutes. Missing time ranges remain gaps; the dashboard must not interpolate them.

## Open questions for the Phase 1 report

- Whether `cached_input_tokens` is a subset of `input_tokens` in all observed Codex event variants.
- Whether a response-item model override is always present when a session changes model.
- Which Claude quota failures can be represented without suggesting credential refresh.
