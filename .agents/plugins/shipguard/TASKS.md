# ShipGuard Tasks

- [x] Scaffold ShipGuard plugin structure, docs (00-20), rules, skills, reviewer agent, and core scripts
- [x] Fix Windows/Antigravity plugin paths (`python`, `scripts/...`), add SVG logo and MIT `LICENSE`, pass `agy plugin validate --strict`
- [x] Add comprehensive unit tests for `core.py` (FR5 `tree`, FR6 `graph`, FR7 `scan`, FR8 `ship_check`, secret patterns, command classification)
- [x] Add end-to-end subprocess tests for `guard.py` (stdin/stdout, malformed JSON fallback) and `mcp_server.py` (JSON-RPC stdio)
- [x] Implement audit log for denied and `force_ask` hook decisions (`audit_log.jsonl`, never logging raw secret values) + MCP `audit_log` tool + tests
- [x] Update `README.md`, `docs/03-SRS.md`, `docs/10-MCP-API.md`, and `HANDOFF.md` to reflect implemented features and verified test counts
- [x] Make `guard.py` universal (Antigravity, Claude Code, Cursor, generic/future payloads)
- [x] Add `project_brief` and `find_symbol` productivity tools to `core.py` and `mcp_server.py`
- [x] Add universal `scripts/shipguard.py` CLI + `adapter` config generator and `docs/21-UNIVERSAL.md`
- [x] Deepen security detection (OpenAI/Anthropic/Slack/Stripe/JWT/DB URLs, Shannon entropy, sensitive file targets, Windows/infra command policies)
- [x] Add `code_health` MCP/CLI tool, git branch & entrypoint detection in `project_brief`, and `.env` gitignore check in `ship_check`
