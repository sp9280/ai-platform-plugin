# Workflow
Antigravity is moving workflows into skills, so each workflow here is a chain of skills.

```mermaid
flowchart TD
  I[Request] --> P[plan-feature]
  P --> G{Approved?}
  G -- no --> P
  G -- yes --> B[Build]
  B --> H{Hook}
  H -- deny --> B
  H -- allowed --> T[Test]
  T -- fail --> B
  T -- pass --> S[security-scan]
  S --> C[ship-check]
  C --> D[write-docs, demo-pitch]
```
