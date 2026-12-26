"""Minimal MCP stdio server (newline-delimited JSON-RPC)."""
import json, os, sys
import core

TOOLS = {"repo_tree": (core.tree, "List project files"),
         "import_graph": (core.graph, "Mermaid graph of imports"),
         "secret_scan": (core.scan, "Scan files for secrets"),
         "ship_check": (core.ship_check, "Submission readiness checklist"),
         "audit_log": (core.read_audit_log, "Show recent denied and force_ask hook events")}
SCHEMA = {"type": "object", "properties": {"path": {"type": "string", "description": "Absolute project root"}}, "required": ["path"]}

def handle(m):
    method, p = m.get("method"), m.get("params") or {}
    if method == "initialize":
        return {"protocolVersion": p.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                "serverInfo": {"name": "shipguard", "version": "0.1.0"}}
    if method == "ping": return {}
    if method == "tools/list":
        return {"tools": [{"name": n, "description": d, "inputSchema": SCHEMA} for n, (_, d) in TOOLS.items()]}
    if method == "tools/call":
        name, path = p.get("name"), (p.get("arguments") or {}).get("path", "")
        if name not in TOOLS or not os.path.isdir(path):
            return {"content": [{"type": "text", "text": "Unknown tool or bad path"}], "isError": True}
        return {"content": [{"type": "text", "text": TOOLS[name][0](path)}]}
    raise KeyError(method)

for line in sys.stdin:
    try: m = json.loads(line)
    except ValueError: continue
    if "id" not in m: continue
    try: out = {"result": handle(m)}
    except Exception as e: out = {"error": {"code": -32601, "message": str(e)}}
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], **out}), flush=True)
