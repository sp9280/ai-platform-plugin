# Hooks
Event: PreToolUse on command and file-write tools.
Input (stdin): `{"toolCall": {"name": "...", "args": {...}}}`
Output (stdout): `{"decision": "deny|ask|force_ask", "reason": "..."}`

**Verify first.** The hook command uses a path relative to the project root. If your Antigravity version runs hooks from another folder, use an absolute path in `hooks.json`. A hook that gives no answer can block every tool call.

On Windows change `python3` to `python` in `hooks.json` and `mcp_config.json`.
