# Software Requirements Specification
## Functional
| ID | Requirement | Verified by |
|---|---|---|
| FR1 | Deny content matching a secret pattern | test_secret_write_denied |
| FR2 | Deny listed destructive commands | test_destructive_denied |
| FR3 | Force approval for risky commands | test_risky_needs_approval |
| FR4 | Leave safe commands to normal permissions | test_safe_uses_normal_permissions |
| FR5 | Return a project file tree (max 400) | manual |
| FR6 | Return Mermaid import graph (max 150 edges) | manual |
| FR7 | Scan files up to 500 KB | manual |
| FR8 | Report readiness PASS/FAIL | manual |
## Non-functional
Standard library only, hook timeout 10 s, offline, errors answer with an approval request.
