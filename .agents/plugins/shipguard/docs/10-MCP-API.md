# MCP API
All tools take `{"path": "<absolute project root>"}` and return text.

| Tool | Args | Returns |
|---|---|---|
| project_brief | `path` | Stack, manifests, test files, counts |
| repo_tree | `path` | Relative file paths |
| import_graph | `path` | Mermaid `graph LR` |
| find_symbol | `path`, `query` | Symbol definitions / code matches |
| code_health | `path` | Largest files, total LOC, `TODO`/`FIXME` markers |
| secret_scan | `path` | `file:line kind`, never the value |
| ship_check | `path` | PASS/FAIL lines |
| audit_log | `path` | Recent `deny` and `force_ask` hook events |
| audit_summary | `path` | Counts of blocked and gated actions |
| full_report | `path` | Readiness, scan, audit and graph as Markdown |

Unknown tool or bad path returns `isError: true`.
