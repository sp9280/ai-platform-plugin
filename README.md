# AI Platform Plugin (`ai-platform-plugin`)

A zero-dependency, local-first **AI Platform toolkit** packaged as a proper **Agent Plugins 1.1.0 / Google Antigravity plugin** with a working stdio **MCP server**.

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
