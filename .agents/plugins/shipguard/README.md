# ShipGuard

A Google Antigravity plugin that gates risky agent actions and checks submission readiness.

## Problem
In a hackathon the agent writes code and runs commands fast. One committed key or forced push can cost hours.

## Features
- Hook: denies likely secrets and a few destructive commands; forces approval for risky ones, and logs `deny`/`force_ask` events to `audit_log.jsonl` (without raw secrets).
- MCP tools: `repo_tree`, `import_graph`, `secret_scan`, `ship_check`, `audit_log`.
- 6 skills, 1 reviewer subagent, always-on rules.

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
