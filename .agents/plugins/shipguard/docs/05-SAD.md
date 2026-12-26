# Software Architecture Document
```mermaid
flowchart LR
  U[User] --> A[Antigravity agent]
  A --> R[Rules and skills]
  A --> H[guard.py hook]
  A --> M[mcp_server.py]
  H --> C[core.py]
  M --> C
  C --> P[(Project files)]
```
## Decisions
| Decision | Why | Trade-off |
|---|---|---|
| Regex detection | Fast, explainable | Misses and false positives |
| No MCP SDK | No install step | Only basic protocol |
| Hook enforces, rules advise | Rules can be ignored by a model | Hook needs Python |
