# Handoff

## What changed
- Deepened `scripts/core.py` secret detection (OpenAI, Anthropic, Slack, Stripe, JWT, DB URLs with credentials, plus Shannon entropy check for unknown high-entropy tokens while ignoring placeholders).
- Expanded `DENY` and `ASK` command policies for Windows (`Remove-Item`, `del`, `rmdir`), infra (`docker`, `kubectl`, `terraform`), and PowerShell encoded/iex commands.
- Added sensitive file target protection in `scripts/guard.py` (`.env*`, `.pem`, `.key`, `id_rsa`, `id_ed25519` -> `force_ask`).
- Added `code_health` (LOC, largest files, `TODO`/`FIXME`/`HACK`/`XXX` markers) to `core.py`, `mcp_server.py` (8 tools total), and `shipguard.py` (`health`).
- Enriched `project_brief` (git branch + entrypoints) and `ship_check` (`No unignored .env`).
- Expanded unit & subprocess tests and updated docs (`README.md`, `10-MCP-API.md`, `12-SECURITY.md`).

## What failed
- Nothing failing.

## What is next
- Ready for demo and submission.
