# Graphs
## Command decision
```mermaid
flowchart TD
  X[Tool call] --> S{Secret pattern?}
  S -- yes --> D[deny]
  S -- no --> R{Command?}
  R -- no --> A[ask]
  R -- yes --> Y{Deny list?}
  Y -- yes --> D
  Y -- no --> Z{Risky list?}
  Z -- yes --> F[force_ask]
  Z -- no --> A
```
## MCP sequence
```mermaid
sequenceDiagram
  Agent->>Server: initialize
  Agent->>Server: tools/list
  Agent->>Server: tools/call(path)
  Server-->>Agent: text result
```
