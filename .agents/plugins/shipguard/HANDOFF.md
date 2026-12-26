# Handoff

## What changed
- Made `scripts/guard.py` universal: auto-detects Antigravity (`toolCall`), Claude Code (`tool_name`/`tool_input`), Cursor (`hook_event_name`/`command`), and generic/future agent payloads, with `--format` override.
- Added `project_brief` and `find_symbol` productivity tools to `scripts/core.py` and `scripts/mcp_server.py` (now 7 MCP tools total, v0.2.0).
- Added `scripts/shipguard.py` universal CLI (`brief`, `search`, `tree`, `graph`, `scan`, `check`, `audit`, `adapter`) for shell-only or future agents.
- Added `docs/21-UNIVERSAL.md` and updated `README.md`, `docs/10-MCP-API.md`, and `plugin.json`.
- Expanded tests in `tests/test_guard.py`, `tests/test_core.py`, and `tests/test_mcp_server.py`.

## What failed
- Nothing failing.

## What is next
- Ready for use with any AI coding agent and hackathon submission.
