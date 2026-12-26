---
name: map-repo
description: Show project tree and import graph. Use when asked to explain or map a codebase.
---

# map-repo

1. Call `repo_tree` with the absolute project root.
2. Call `import_graph` with the same path.
3. Show the Mermaid graph and name the 3 files to read first.
4. Say that the graph comes from regex matching and may miss dynamic imports.
