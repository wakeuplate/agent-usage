# Agent Usage project rules

@AGENTS.md

## Agent Usage overlay

This repository extends upstream `claude-usage`; the rules below take precedence for this project:

- The product is Agent Usage Dashboard. Keep the upstream visual language unless the plan explicitly says otherwise.
- The application database must be independent: `%LOCALAPPDATA%\\AgentUsage\\usage.db` by default. Never read, migrate, or write `C:\\Users\\user\\.claude\\usage.db`.
- Never modify the sibling `claude-usage-zh` or `usage-tray` projects unless the user explicitly authorizes it.
- Do not read raw credentials into fixtures, logs, screenshots, commits, or error messages. Quota collectors are read-only by default and must not refresh or write credentials.
- Phase 0–1 may create only synthetic or sanitized fixtures. Do not scan real user history as part of tests.
- Follow `PLAN.md` for phase gates. Phase 1 ends with a report for daytime user review; do not continue into Phase 2 automatically.
