# 5-Hour Hackathon Execution Plan

A strict 5-hour workload split designed to take both the **Search for Agents** engine (`src/search/`) and the **ShipGuard** universal plugin (`.agents/plugins/shipguard/`) from scaffold to verified leaderboard submission.

| Window | Focus | Deliverables | Gate / Verification |
|---|---|---|---|
| **Hour 0–1** | Core & Live Search | `AgentSearchEngine` (`/find`, `/inspect`, `/open`), live DuckDuckGo + Lite + Wikipedia OpenSearch fallback, query cache | `npm test` + `MODE=check` smoke check pass |
| **Hour 1–2** | Robustness & Slicing | `slicer.js` markdown tables, list/paragraph preservation, non-HTML fallback, prompt-injection & login-wall detection, inflight deduplication, 64KB/256KB payload caps | `npm test` passes with new edge-case tests |
| **Hour 2–3** | Universal Safety Gate | ShipGuard universal `guard.py` (Antigravity, Claude Code, Cursor, generic), 8-tool MCP server (`project_brief`, `find_symbol`, `code_health`, `secret_scan`, `ship_check`, `audit_log`), universal `shipguard.py` CLI | `python -m unittest discover -s .agents/plugins/shipguard/tests -v` (18/18) + `agy plugin validate --strict` |
| **Hour 3–4** | Practice Benchmark Loop | Run `MODE=practice ENGINE_CMD="node src/search/http-server.js" bash run-benchmark.sh`, inspect missed tasks, tune ranking/slicing, verify score increase | Practice score improves over baseline; zero `too_large` or `timeout` errors |
| **Hour 4–5** | Final Submission & Demo | Run `MODE=final`, verify `shipguard.py check .` & `secret_scan`, record 3-minute demo video, finalize write-up, push final commit to `origin/main` | `MODE=final` graded on leaderboard + clean `git status` |

## Quick Commands

```bash
# 1. Run Node.js search & platform tests
npm test

# 2. Run ShipGuard Python tests & strict plugin validation
python -m unittest discover -s .agents/plugins/shipguard/tests -v
agy plugin validate .agents/plugins/shipguard --strict
python .agents/plugins/shipguard/scripts/shipguard.py check .agents/plugins/shipguard

# 3. Smoke-check the HTTP search engine
MODE=check ENGINE_CMD="node src/search/http-server.js" bash run-benchmark.sh

# 4. Run practice / final benchmark (set NAME, TEAM_NAME, EMAIL or RESUME in .env)
MODE=practice ENGINE_CMD="node src/search/http-server.js" bash run-benchmark.sh
MODE=final ENGINE_CMD="node src/search/http-server.js" bash run-benchmark.sh
```
