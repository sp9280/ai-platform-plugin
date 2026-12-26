"""Self-check: python doctor.py"""
import json, os, subprocess, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(script, text):
    return subprocess.run(
        [sys.executable, os.path.join(BASE, "scripts", script)],
        input=text,
        capture_output=True,
        text=True,
        timeout=20,
    ).stdout


def checks():
    yield "Python 3.8+", sys.version_info >= (3, 8)
    for name in ("plugin.json", "hooks.json", "mcp_config.json"):
        try:
            with open(os.path.join(BASE, name), encoding="utf-8") as f:
                json.load(f)
            yield f"{name} parses", True
        except (OSError, ValueError):
            yield f"{name} parses", False
    try:
        bad = json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf /"}}})
        yield "Guard denies a destructive command (not executed)", json.loads(run("guard.py", bad))["decision"] == "deny"
    except (ValueError, KeyError, subprocess.TimeoutExpired):
        yield "Guard answers", False
    try:
        out = run("mcp_server.py", '{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n')
        yield "MCP server lists tools", bool(json.loads(out)["result"]["tools"])
    except (ValueError, KeyError, subprocess.TimeoutExpired):
        yield "MCP server answers", False


if __name__ == "__main__":
    results = list(checks())
    for name, ok in results:
        print("PASS" if ok else "FAIL", name)
    sys.exit(0 if all(ok for _, ok in results) else 1)
