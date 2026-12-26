# AI Platform Plugin (`ai-platform-plugin`)

A zero-dependency, local-first **AI Platform toolkit** packaged as a proper **Agent Plugins 1.1.0 / Google Antigravity plugin** with a working stdio **MCP server**.

## What Our Project Is Based On & How It Differs

This project combines **three integrated layers** so AI coding agents work faster, spend fewer tokens, and stay safe:

1. **Token-Budgeted Agent Search Engine (`src/search/`)**:
   - Implements the `agent-search/1` HTTP contract (`POST /find`, `POST /inspect`, `POST /open`, `GET /health`, `GET /stats`, `POST /diagnose`).
   - Instead of dumping full 500KB+ HTML pages into an LLM context, it slices pages into structured sections and Markdown tables, strips hidden prompt injections and boilerplate, and ranks slices with **IDF + phrase-match scoring**—typically saving **75%+ context tokens**.
   - Routes queries across **SEC EDGAR (10-K)**, **Wikipedia FTS**, **Wikisource (legal opinions)**, **IETF RFCs**, **IANA registries**, **Python PEPs**, **PostgreSQL docs**, and **DuckDuckGo**, with optional **Gemini API (`GEMINI_API_KEY`)** developer-problem diagnosis.
2. **AI Model Router & Cost Estimator (`src/`)**:
   - Task-aware routing across Gemini and peer models by capability, context window, cost ceiling, and latency priority, plus strict `{{variable}}` prompt templating and live telemetry (`GET /stats`).
3. **ShipGuard Universal Safety Gate (`.agents/plugins/shipguard/`)**:
   - Unlike passive prompt-only rules, ShipGuard enforces a **strict-by-default `PreToolUse` hook** across Antigravity, Claude Code, Cursor, and generic agents, pairs it with **entropy + pattern secret detection**, **git pre-commit & history scanning**, and **10 MCP tools** + a standalone CLI.

## What's Included

- **Core AI Platform (`src/`)**
  - `registry.js` — Model catalog & task-aware router (filter by capability, context window, budget, latency priority)
  - `prompt.js` — `{{variable}}` prompt template renderer, strict variable validator, and token/cost estimator
  - `pipeline.js` — Multi-step AI workflow pipeline runner with step tracing and retry support
  - `mcp-server.js` — Stdio JSON-RPC 2.0 MCP server (`list_models`, `route_model`, `render_prompt`, `estimate_cost`, `run_pipeline`)
  - `cli.js` — Command-line interface for local testing and scripting
- **Antigravity Plugin Bundle (repo root)**
  - `plugin.json` — Agent Plugins manifest
  - `mcp.json` — Stdio MCP server registration (`${PLUGIN_ROOT}/src/mcp-server.js`)
  - `rules/AGENTS.md` — Always-on guidelines for using the AI platform tools
  - `skills/route-model/SKILL.md` — Skill for selecting the right model
  - `skills/design-prompt/SKILL.md` — Skill for templating and budgeting prompts
  - `skills/run-ai-pipeline/SKILL.md` — Skill for composing and running multi-step AI pipelines
- **Tests (`test/`)**
  - Full `node:test` suite covering core modules and end-to-end MCP stdio protocol verification

## Quick Start

```bash
# Run unit & MCP integration tests
npm test

# List registered models
node src/cli.js models

# Route a task to the best model
node src/cli.js route --capability reasoning --max-input-cost 5 --context 32000

# Estimate prompt cost
node src/cli.js estimate --model gemini-2.5-pro --text "Summarize this design doc..." --output-tokens 500
```

## Install as an Antigravity Plugin

```bash
agy plugin install https://github.com/sp9280/ai-platform-plugin
```

## License

MIT
