# ShipGuard Search — Hack the Flame 2.0 Submission

**Team:** Off By One (`griffin`)  
**Engine:** `ShipGuard Search` (`agent-search/1`)  
**Repository:** https://github.com/sp9280/ai-platform-plugin  

## 1. What ShipGuard Search Does
`ShipGuard Search` is a local-first, security-hardened search and page-slicing engine implementing the `agent-search/1` HTTP contract (`POST /find`, `POST /inspect`, `POST /open`, plus `GET /`, `GET /health`, `GET /stats`, `POST /diagnose`).

Instead of dumping full web pages into an agent's context window, it:
- **Routes queries to primary sources** (`secEdgarSearch` with CIK + fiscal-year pinning for SEC 10-K filings, `caseLawSearch` via `static.case.law` for federal/Supreme Court opinions, `wikipediaSearch` with 2-hop entity expansion, `endoflifeSearch` + `sqlite.org/chronology.html`, `peps.python.org`, `rfc-editor.org`, `iana.org`, `aclanthology.org`, `postgresql.org`, and role-aware cloud docs).
- **Slices pages into addressable sections and markdown tables** (`src/search/slicer.js`): extracts balanced leaf `<table>`s as compact markdown, parses structured JSON (`endoflife.date`, `static.case.law`), and chunks prose cleanly so `/inspect` returns an IDF-weighted outline and `/open` returns only the requested slice.
- **Defends the agent at retrieval time**: strips hidden HTML/CSS prompt injections (`display:none`, `visibility:hidden`, `opacity:0`, `font-size:0`, `sr-only`, HTML comments) and emits `injection`, `login_required`, `outdated`, and `partial` warnings; handles authenticated benchmark test sites (`cookie` / `login_url` form + JSON login).
- **Pairs with ShipGuard (`v0.3.0`)**: a standard-library-only Python plugin (`.agents/plugins/shipguard/`) providing `PreToolUse` command & secret gating, pre-commit & git-history secret scanning, and MCP diagnostic tools.

## 2. How We Used Produck
- Paired the Produck plugin and opened the **Search for Agents** (`flame`) challenge brief.
- Built the `agent-search/1` HTTP server and Produck-styled live telemetry dashboard (`GET /`) with `/stats` and `/diagnose`.
- Used `run-benchmark.sh` (`MODE=check` and `MODE=practice`) iteratively against the 55-task Hack the Flame benchmark to diagnose and fix real failure modes: `FY20XX` regex pinning in SEC EDGAR, `endoflife.date` table column truncation (`lts`), `static.case.law` federal reporter lookup, 404 cloud doc URLs, and 2-hop Wikipedia ranking.

## 3. Running Locally
```bash
npm test
PORT=8787 ENGINE_CMD="node src/search/http-server.js" QUERY="RFC 9113 SETTINGS_MAX_FRAME_SIZE" bash run-benchmark.sh
```

## 4. 3-Minute Demo Script
- **0:00–0:35 — Problem & Hook:** Show why dumping raw 10-K HTML or Wikipedia pages blows up agent token budgets and exposes agents to hidden prompt injections.
- **0:35–1:25 — Live `/find` -> `/inspect` -> `/open` Walkthrough:** Start `node src/search/http-server.js`, open `http://127.0.0.1:8787/` (Produck-styled dashboard), query an SEC 10-K / `static.case.law` opinion / RFC, show `/inspect` returning ranked slices (`table` + `section`) and `/open` returning only the exact slice with `tokensSaved`.
- **1:25–2:15 — Safety & Hardening:** Show `slicer.js` stripping hidden prompt injections (`warnings: [{ code: "injection" }]`) and ShipGuard's `doctor.py` + `PreToolUse` hook blocking leaked secrets.
- **2:15–3:00 — Benchmark Iteration & Results:** Show `run-benchmark.sh` (`MODE=practice`) logs progressing through the 55 tasks and the updated leaderboard score.
