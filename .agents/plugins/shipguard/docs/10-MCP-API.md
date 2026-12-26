# MCP API
All tools take `{"path": "<absolute project root>"}` and return text.

| Tool | Returns |
|---|---|
| repo_tree | Relative file paths |
| import_graph | Mermaid `graph LR` |
| secret_scan | `file:line kind`, never the value |
| ship_check | PASS/FAIL lines |
| audit_log | Recent `deny` and `force_ask` hook events |

Unknown tool or bad path returns `isError: true`.
