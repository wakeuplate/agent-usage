# Agent Usage Dashboard Status

## Current phase

Phase 0–1: bootstrap and data-source/safety spike.

## Completed

- Fixed upstream baseline at `v1.5.5` (`3eea154474e93761f774ed38beeaf45baf838a45`).
- Created branch `codex/agent-usage-bootstrap`.
- Preserved upstream test suite and confirmed 147 tests pass on Python 3.12.10.
- Confirmed the project database overlay: `%LOCALAPPDATA%\\AgentUsage\\usage.db`.
- Added synthetic fixtures and the Phase 1 data contract.
- Recorded the upstream test baseline and the UsageTray safety findings in `docs/phase1-safety-report.md`.

## In progress

- Phase 1 report is ready for daytime user review.

## Next checkpoint

Stop after Phase 1 and wait for daytime user review. Do not start Phase 2 or implement the built-in collector in this goal.

## Decision recorded

User accepts the read-only Claude quota collector trade-off. The undocumented endpoint may change or fail; this affects only Claude quota freshness, not token history. Local installs prefer fresh UsageTray sanitized snapshots and do not duplicate quota requests.

## Guardrails

- No Phase 2 implementation in this goal.
- No changes to `usage-tray`, `claude-usage-zh`, `C:\\Users\\user\\.claude\\`, GitHub remotes, or credentials.
- No real user data in the repository.
