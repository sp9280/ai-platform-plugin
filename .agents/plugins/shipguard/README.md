# ShipGuard

A universal, zero-dependency plugin that boosts AI agent productivity and gates risky actions across Antigravity, Claude Code, Cursor, Codex/Gemini CLI, and any MCP- or shell-capable agent.

## Problem
In a hackathon the agent writes code and runs commands fast. One committed key or forced push can cost hours, and agents waste turns orienting themselves in unfamiliar repos.

## Features
- **Universal Hook (`scripts/guard.py`)**: auto-detects Antigravity, Claude Code, Cursor, and generic/future agent payloads; denies secrets (pattern + entropy) and destructive commands, forces approval for risky commands and sensitive file targets (`.env*`, `.pem`, `.key`), and logs `deny`/`force_ask` events to `audit_log.jsonl`.
- **Universal MCP Server (`scripts/mcp_server.py`)**: `project_brief`, `repo_tree`, `import_graph`, `find_symbol`, `code_health`, `secret_scan`, `ship_check`, `audit_log`, `audit_summary`, `full_report`.
- **Universal CLI (`scripts/shipguard.py`)**: `brief`, `search`, `tree`, `graph`, `health`, `scan`, `check`, `audit`, and `adapter <agent>` for shell-only or future agents.
- **Git Pre-Commit, History & Release**: `scripts/precommit.py` (checks staged blobs), `scripts/history.py` (scans git diff history), `scripts/report.py` (`SHIPGUARD_REPORT.md`), `scripts/install.py` (one-command project installer), `scripts/doctor.py` (self-check), `scripts/release_check.py`, `scripts/package.py` (`dist/shipguard.zip`), and `scripts/probe.py` / `scripts/bench.py`.

## Troubleshooting & Uninstall
- Run `python .agents/plugins/shipguard/scripts/doctor.py` to verify Python, configs, hook, and MCP server.
- To uninstall, delete `.agents/plugins/shipguard/` and remove the ShipGuard line from `.git/hooks/pre-commit`.
- **Agent Instructions**: 6 `SKILL.md` workflows, 1 `reviewer` subagent, and `rules/AGENTS.md`.

## Quick start
1. Copy this folder to `<project>/.agents/plugins/shipguard/`.
2. Run `python -m unittest discover -s .agents/plugins/shipguard/tests`.
3. Open the project in Antigravity and check Customizations for ShipGuard.
4. Ask: "Are we ready to submit?"

Needs Python 3.8+. No third-party packages or API keys.

## Limits
Pattern matching catches common mistakes only. It is not a sandbox or a full security scanner.

## Docs
Start at `docs/00-INDEX.md`.
