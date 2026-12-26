# Universal Agent Support

ShipGuard is designed to work with **any AI coding agent** (current or future) through three zero-dependency layers:

1. **Universal MCP Server (`scripts/mcp_server.py`)**
   - Works with any MCP-compatible client (Antigravity, Claude Code, Cursor, Windsurf, Cline, Zed, custom agents).
   - Tools: `project_brief`, `repo_tree`, `import_graph`, `find_symbol`, `secret_scan`, `ship_check`, `audit_log`.
2. **Universal PreToolUse Hook (`scripts/guard.py`)**
   - Auto-detects payloads from **Antigravity** (`toolCall`), **Claude Code** (`tool_name` / `tool_input`), **Cursor** (`hook_event_name` / `command`), and generic/future agents (`command`, `tool`/`input`/`arguments`).
   - Use `--format auto|antigravity|claude|cursor|generic` to force a specific response schema.
3. **Universal CLI (`scripts/shipguard.py`)**
   - For shell-only agents, CI/CD, or agents without MCP/hook support:
     - `python scripts/shipguard.py brief .`
     - `python scripts/shipguard.py search <query> .`
     - `python scripts/shipguard.py tree .`
     - `python scripts/shipguard.py graph .`
     - `python scripts/shipguard.py scan .`
     - `python scripts/shipguard.py check .`
     - `python scripts/shipguard.py audit`
     - `python scripts/shipguard.py adapter <antigravity|claude|cursor|mcp|agents>`
4. **Open Agent Instructions (`rules/AGENTS.md` + `skills/`)**
   - Follows the open `AGENTS.md` and `SKILL.md` conventions supported across modern AI coding agents.
