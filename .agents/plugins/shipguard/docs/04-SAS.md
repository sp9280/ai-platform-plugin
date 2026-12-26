# Software Architecture Specification
## Style
Plugin bundle: instructions (rules, skills, agent), enforcement (hook), tools (MCP).
## Constraints
- Python standard library.
- Hook and MCP share `core.py`.
- Paths assume a project-level install.
## Quality priorities
1. Safety 2. Demo reliability 3. Simplicity 4. Extensibility
