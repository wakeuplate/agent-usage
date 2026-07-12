# Release-readiness review — 2026-07-12

## Scope

This batch hardens the current Agent Usage Dashboard without enabling the deferred built-in Claude quota collector or publishing to GitHub.

## Completed

- Documented Codex token sources, project attribution, privacy boundary, and the intentional absence of Codex cost estimates in `README.md`.
- Added an Unreleased changelog entry for Codex project attribution and the Codex · By Project chart.
- Added a migration/backfill regression test for existing Codex events.
- Verified that the independent `codex_turns.project_name` column and index are additive and do not touch the upstream Claude database.

## Verification

- `python -m py_compile dashboard.py codex_adapter.py agent_usage_store.py agent_usage_ingest.py cli.py scanner.py`
- `python -m unittest discover -s tests -q` — **158 tests passed**
- `git diff --check` — passed
- Existing local dashboard API smoke check — HTTP 200 and expected data fields returned.

## Remaining decisions before publication

- Decide whether Codex project labels should be shown as the final two path components or replaced with a user-configurable naming rule.
- The dashboard now includes a separately labelled Codex credit estimate; decide later whether to support additional/legacy workspace rate cards.
- Review the real-data dashboard visually, then decide whether to proceed with packaging or GitHub publication.
