# Agent Usage Dashboard

[繁體中文版 README](README.zh-TW.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![claude-code](https://img.shields.io/badge/claude--code-black?style=flat-square)](https://claude.ai/code)
[![Companion: burnstop](https://img.shields.io/badge/companion-burnstop-blue?style=flat-square)](https://github.com/phuryn/burnstop)

**A local, privacy-first usage dashboard for Claude Code and Codex.**

This project is an Agent Usage Dashboard fork of [phuryn/claude-usage](https://github.com/phuryn/claude-usage). It keeps the upstream Claude token views and adds Codex token analysis, UsageTray-compatible quota snapshots, cross-agent summaries, and Traditional Chinese UI labels.

### What makes this different

- **One dashboard for two agents:** Claude token history and Codex token events live in the same report, with separate labels where their data models differ.
- **Token and quota stay separate:** token charts show historical activity; five-hour and weekly quota charts show current capacity windows.
- **Useful Codex breakdowns:** daily, hourly, model, project, and session views are shown when the local Codex events provide those fields.
- **UsageTray reuse:** quota snapshots can be read from your existing [wakeuplate/usage-tray](https://github.com/wakeuplate/usage-tray) data, so the dashboard does not require UsageTray to be installed and does not duplicate a fresh request when a sanitized snapshot is available.
- **Privacy-first local storage:** the application uses its own database and never writes back to Claude or Codex credentials.

Claude Code writes detailed usage logs locally — token counts, models, sessions, projects — regardless of your plan. This dashboard reads those logs and turns them into charts and cost estimates. Works on API, Pro, and Max plans.

## Dashboard preview

![Agent Usage Dashboard overview](docs/agent-usage-overview.png)

The dashboard keeps Claude Token history, Codex Token analysis, and quota windows in one dark, bilingual-ready interface. The screenshot shows a local data snapshot; totals and available sections depend on the user's local logs.

Available as a **web app** (`python cli.py dashboard`) and as a [**VS Code extension**](https://marketplace.visualstudio.com/items?itemName=PawelHuryn.claude-usage-phuryn).

**Upstream:** [phuryn/claude-usage](https://github.com/phuryn/claude-usage)<br>
**Traditional Chinese terminology:** [joshhu/claude-usage](https://github.com/joshhu/claude-usage)

---

## Quota data limitation

The optional Claude quota panel uses the same read-only approach used by UsageTray: it reads the existing local Claude login state in memory and requests the current usage window from Claude's OAuth usage endpoint. That endpoint is not a publicly documented, long-term stability guarantee. Claude may change or disable it, or the login state may expire.

If that happens, only the Claude quota panel becomes unavailable or stale. Token history and the rest of the dashboard continue to work. This project does not automatically refresh or write back Claude credentials. When [UsageTray](https://github.com/wakeuplate/usage-tray) is installed, Agent Usage prefers its fresh sanitized snapshot and avoids an extra quota request. UsageTray is optional because Agent Usage includes compatible snapshot-reading behavior itself. Quota collection is best-effort and must not be treated as an official billing or account record.

## What this tracks

Works on **API, Pro, and Max plans** — Claude Code writes local usage logs regardless of subscription type. This tool reads those logs and gives you visibility that Anthropic's UI doesn't provide.

Captures usage from:
- **Claude Code CLI** (`claude` command in terminal)
- **VS Code extension** (Claude Code sidebar)
- **Dispatched Code sessions** (sessions routed through Claude Code)

**Not captured:**
- **Cowork sessions** — these run server-side and do not write local JSONL transcripts

---

## Requirements

- Python 3.8+
- No third-party packages — uses only the standard library (`sqlite3`, `http.server`, `json`, `pathlib`)

> Anyone running Claude Code already has Python installed.

## Quick Start

No `pip install`, no virtual environment, no build step.

### macOS / Linux (Homebrew)
```
brew tap phuryn/claude-usage https://github.com/phuryn/claude-usage
brew install phuryn/claude-usage/claude-usage
claude-usage dashboard
```

> Homebrew has disabled installing a formula from an arbitrary raw URL, so tap the repo first (thanks @adrianlungu for the working incantation in #46).

After install, the `claude-usage` command is on your `PATH` and accepts the same subcommands as `python cli.py` (`scan`, `today`, `stats`, `dashboard`).

### Any OS (uv tool / pipx)
```
uv tool install git+https://github.com/phuryn/claude-usage
claude-usage dashboard
```

Installs the `claude-usage` command without a clone (works with [`pipx`](https://pipx.pypa.io/) too: `pipx install git+https://github.com/phuryn/claude-usage`). The tool stays dependency-free — this only adds packaging metadata, no third-party runtime deps (#144).

### macOS / Linux (clone)
```
git clone https://github.com/wakeuplate/agent-usage
cd agent-usage
python3 cli.py dashboard
```

### Windows
```
git clone https://github.com/wakeuplate/agent-usage
cd agent-usage
python cli.py dashboard
```

### Docker
```
git clone https://github.com/phuryn/claude-usage
cd claude-usage
bash scripts/run-docker.sh
```

Opens the dashboard at **http://localhost:9898**.

The script builds the image, then runs the container with:
- `~/.claude` mounted **read-only** — the container can read your transcripts but cannot modify them
- A named Docker volume (`claude-usage-data`) for the SQLite database — persisted across restarts, isolated from your home directory

---

## Usage

> On macOS/Linux, use `python3` instead of `python` in all commands below. If you installed via Homebrew, replace `python cli.py` with `claude-usage`.

```
# Scan JSONL files and populate the Agent Usage database
python cli.py scan

# Show today's usage summary by model (in terminal)
python cli.py today

# Show the last 7 days (per-day breakdown + by-model totals)
python cli.py week

# Show all-time statistics (in terminal)
python cli.py stats

# Scan + open browser dashboard at http://localhost:8080
python cli.py dashboard

# Custom host and port
python cli.py dashboard --host 0.0.0.0 --port 9000

# Environment variables are also supported
HOST=0.0.0.0 PORT=9000 python cli.py dashboard

# Scan a custom projects directory
python cli.py scan --projects-dir /path/to/transcripts
```

The scanner is incremental — it tracks each file's path and modification time, so re-running `scan` is fast and only processes new or changed files.

By default, the scanner checks both `~/.claude/projects/` and the Xcode Claude integration directory (`~/Library/Developer/Xcode/CodingAssistant/ClaudeAgentConfig/projects/`), skipping any that don't exist. Use `--projects-dir` to scan a custom location instead.

---

## How it works

Claude Code writes one JSONL file per session to `~/.claude/projects/`. Each line is a JSON record; `assistant`-type records contain:
- `message.usage.input_tokens` — raw prompt tokens
- `message.usage.output_tokens` — generated tokens
- `message.usage.cache_creation_input_tokens` — tokens written to prompt cache
- `message.usage.cache_read_input_tokens` — tokens served from prompt cache
- `message.model` — the model used (e.g. `claude-sonnet-4-6`)

`scanner.py` parses those files and stores the data in an independent SQLite database. On Windows the default is `%LOCALAPPDATA%\\AgentUsage\\usage.db`; set `AGENT_USAGE_DB` to override it. The application never migrates or writes the upstream `~/.claude/usage.db`.

`dashboard.py` serves a single-page dashboard on `localhost:8080` with Chart.js charts (loaded from CDN). It auto-refreshes every 30 seconds and supports model filtering and a date-range dropdown with bookmarkable URLs. A sticky section nav jumps between sections, and every chart/table can be collapsed (remembered across reloads). The bind address and port can be configured with the `--host` and `--port` flags, or the `HOST` and `PORT` environment variables (defaults: `localhost`, `8080`).

### Codex data

When Codex session JSONL files are available under `~/.codex/sessions/`, Agent Usage reads token-count events into its independent database. The Codex section reports daily tokens and model/project/session breakdowns, plus an average-hourly view. Project names are compact labels derived from the session working directory (`cwd`); the full path is not exposed in the dashboard or exported data. Existing events are re-checked on the next scan so the project label can be backfilled after an upgrade.

Codex usage can also show an estimated **credit** total using the OpenAI Codex token-based rate card. This is credits, not USD and not a statement of your included subscription balance. Models without a known rate remain unpriced; the rate card can differ for legacy Enterprise workspaces.

The dashboard currently applies these credits-per-1M-token rates:

| Model | Input | Cached input | Output |
|---|---:|---:|---:|
| gpt-5.5 | 125 | 12.50 | 750 |
| gpt-5.4 | 62.5 | 6.25 | 375 |
| gpt-5.6-sol | 125 | 12.50 | 750 |
| gpt-5.6-terra | 62.5 | 6.25 | 375 |

These are Codex **credits**, not OpenAI API USD prices. The reference rate card is [OpenAI's Codex rate card](https://help.openai.com/en/articles/20001106-codex-rate-card); a small set of legacy Enterprise workspaces may use different rates.

The Codex section can be grouped by day, model, project, and session because those fields are present in local Codex session JSONL. Claude-only cache-read/cache-creation breakdowns, Claude subagent metadata, and a Codex USD cost table are not inferred when the source does not provide equivalent fields; the dashboard labels Codex credits separately instead. If a source does not expose a Claude-equivalent field, the dashboard intentionally reports that limitation rather than guessing.

---

## Cost estimates

Costs are calculated using **Anthropic API pricing as of June 2026** ([claude.com/pricing#api](https://claude.com/pricing#api)).

**Only models whose name contains `fable`, `mythos`, `opus`, `sonnet`, or `haiku` are included in cost calculations.** Local models, unknown models, and any other model names are excluded (shown as `n/a`).

| Model | Input | Output | Cache Write | Cache Read |
|-------|-------|--------|------------|-----------|
| claude-fable-5 | $10.00/MTok | $50.00/MTok | $12.50/MTok | $1.00/MTok |
| claude-mythos-5 | $10.00/MTok | $50.00/MTok | $12.50/MTok | $1.00/MTok |
| claude-opus-4-8 | $5.00/MTok | $25.00/MTok | $6.25/MTok | $0.50/MTok |
| claude-opus-4-7 | $5.00/MTok | $25.00/MTok | $6.25/MTok | $0.50/MTok |
| claude-opus-4-6 | $5.00/MTok | $25.00/MTok | $6.25/MTok | $0.50/MTok |
| claude-sonnet-4-6 | $3.00/MTok | $15.00/MTok | $3.75/MTok | $0.30/MTok |
| claude-haiku-4-5 | $1.00/MTok | $5.00/MTok | $1.25/MTok | $0.10/MTok |

> **Note:** These are API prices. If you use Claude Code via a Max or Pro subscription, your actual cost structure is different (subscription-based, not per-token).

---

## VS Code extension

If you'd rather see the dashboard inside your editor, the same UI is available as a VS Code extension. Same data, same charts, embedded as an activity-bar sidebar.

[**Install from the VS Code Marketplace →**](https://marketplace.visualstudio.com/items?itemName=PawelHuryn.claude-usage-phuryn)

[**See in Open VSX Registry →**](https://open-vsx.org/extension/PawelHuryn/claude-usage-phuryn)

![VS Code extension — daily usage](docs/usage1.png)
![VS Code extension — hourly + projects](docs/usage2.png)

The Python sources are bundled inside the `.vsix`, so the only end-user requirement is **Python 3.8+ on your `PATH`**. After install, click the gauge icon in the activity bar — the server spawns automatically and the dashboard renders in the sidebar.

See [vscode-extension/README.md](vscode-extension/README.md) for settings, commands, discovery order, and local-install instructions.

---

## Files

| File | Purpose |
|------|---------|
| `scanner.py` | Parses JSONL transcripts and writes to the independent Agent Usage database |
| `dashboard.py` | HTTP server + single-page HTML/JS dashboard |
| `cli.py` | `scan`, `today`, `stats`, `dashboard` commands |
| `Formula/claude-usage.rb` | Homebrew formula — install with `brew tap phuryn/claude-usage` then `brew install phuryn/claude-usage/claude-usage` |
| `vscode-extension/` | VS Code extension — embeds the dashboard inside VS Code |
| `Dockerfile` | Container image definition |
| `scripts/run-docker.sh` | Build and run the dashboard in Docker with a read-only `~/.claude` mount |
