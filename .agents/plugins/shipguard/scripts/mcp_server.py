"""Minimal universal MCP stdio server (newline-delimited JSON-RPC)."""
import json, os, sys
import audit, core, report

PATH_SCHEMA = {
    "type": "object",
    "properties": {"path": {"type": "string", "description": "Absolute project root"}},
    "required": ["path"],
}
SYMBOL_SCHEMA = {
    "type": "object",
    "properties": {
        "path": {"type": "string", "description": "Absolute project root"},
        "query": {"type": "string", "description": "Symbol or text query"},
    },
    "required": ["path", "query"],
}

TOOLS = {
    "project_brief": (lambda p, _a: core.project_brief(p), "Summarize project stack, manifests, and tests", PATH_SCHEMA),
    "repo_tree": (lambda p, _a: core.tree(p), "List project files", PATH_SCHEMA),
    "import_graph": (lambda p, _a: core.graph(p), "Mermaid graph of imports", PATH_SCHEMA),
    "find_symbol": (lambda p, a: core.find_symbol(p, a.get("query", "")), "Search symbol definitions and code", SYMBOL_SCHEMA),
    "code_health": (lambda p, _a: core.code_health(p), "Report largest code files, total LOC, and TODO/FIXME markers", PATH_SCHEMA),
    "secret_scan": (lambda p, _a: core.scan(p), "Scan files for secrets", PATH_SCHEMA),
    "ship_check": (lambda p, _a: core.ship_check(p), "Submission readiness checklist", PATH_SCHEMA),
    "audit_log": (lambda p, _a: core.read_audit_log(p), "Show recent denied and force_ask hook events", PATH_SCHEMA),
    "audit_summary": (lambda p, _a: audit.summary(p), "Counts of blocked and gated actions", PATH_SCHEMA),
    "full_report": (lambda p, _a: report.build(p), "Readiness, scan, audit and graph as Markdown", PATH_SCHEMA),
}


def handle(m):
    method, p = m.get("method"), m.get("params") or {}
    if method == "initialize":
        return {
            "protocolVersion": p.get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "shipguard", "version": "0.2.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [{"name": n, "description": d, "inputSchema": s} for n, (_, d, s) in TOOLS.items()]}
    if method == "tools/call":
        name = p.get("name")
        args = p.get("arguments") or {}
        path = args.get("path", "")
        if name not in TOOLS or not core.safe_root(path):
            return {"content": [{"type": "text", "text": "Unknown tool, bad path, or path outside workspace"}], "isError": True}
        return {"content": [{"type": "text", "text": TOOLS[name][0](path, args)}]}
    raise KeyError(method)


if __name__ == "__main__":
    for line in sys.stdin:
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if "id" not in m:
            continue
        try:
            out = {"result": handle(m)}
        except Exception as e:
            out = {"error": {"code": -32601, "message": str(e)}}
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], **out}), flush=True)
