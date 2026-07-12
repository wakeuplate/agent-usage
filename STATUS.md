# Agent Usage Dashboard Status

## Current phase

Phase 2–4: independent data layer, token dashboard, and UsageTray quota UI.

## Completed

- Fixed upstream baseline at `v1.5.5` (`3eea154474e93761f774ed38beeaf45baf838a45`).
- Created branch `codex/agent-usage-bootstrap`.
- Preserved upstream test suite and confirmed 147 tests pass on Python 3.12.10.
- Confirmed the project database overlay: `%LOCALAPPDATA%\\AgentUsage\\usage.db`.
- Added synthetic fixtures and the Phase 1 data contract.
- Recorded the upstream test baseline and the UsageTray safety findings in `docs/phase1-safety-report.md`.
- Added independent Codex/quota tables, incremental adapters, API payloads, and dashboard sections for Phase 2–4.
- Recorded the Phase 2–4 implementation and test evidence in `docs/phase2-4-report.md`.
- Fixed the real Codex `event_msg` wrapper shape and backfilled 416 Codex token events into the local Agent Usage database.
- Fixed the dashboard default model selection so Codex is visible alongside Claude.
- Split the quota trend into separate five-hour and weekly charts, with bounded time buckets to keep dense UsageTray history readable.

## In progress

- Phase 2–4 implementation and regression verification are complete; the follow-up visual fixes pass 157 tests and a local browser smoke check.
- Added Codex project attribution from sanitized session `cwd` metadata, persisted it independently, and added a Codex · By Project token chart.
- Added Codex estimated credits using the official token-based rate card; credits remain separate from USD and actual subscription billing.
- Added Codex grouping by session tokens; Codex now mirrors the available Claude breakdowns by day, model, project, and session. Claude-only cache/subagent fields and Codex USD billing remain unavailable by source-data limitation.
- Completed the main Traditional Chinese UI pass: date-range controls, chart titles, legends, axis labels, quota tooltips, Codex KPI text, and model-table headers now use the project’s established 繁中 terminology.
- Added a deterministic 用量摘要 panel that compares Claude／Codex totals, share, peak day, top projects, and current quota peak under the active filters.
- Added Codex hourly token aggregation and an average-per-hour chart using the event timestamps already present in Codex JSONL.
- Completed a full-page consistency pass: aligned nested card surfaces, toned down Codex ratio metadata, added dark color-scheme and tabular numerals, and removed redundant Codex chart footers.

## Next checkpoint

This goal stops after Phase 4. Built-in Claude quota collection and publication remain outside this goal. Codex project/session grouping and labelled credit estimation are included. The next checkpoint is daytime visual and real-data review of the completed localization.

## Decision recorded

User accepts the read-only Claude quota collector trade-off. The undocumented endpoint may change or fail; this affects only Claude quota freshness, not token history. Local installs prefer fresh UsageTray sanitized snapshots and do not duplicate quota requests.

## Guardrails

- No built-in Claude quota collector, credential refresh, or credential writeback in this goal.
- No changes to `usage-tray`, `claude-usage-zh`, `C:\\Users\\user\\.claude\\`, GitHub remotes, or credentials.
- No real user data in the repository.
