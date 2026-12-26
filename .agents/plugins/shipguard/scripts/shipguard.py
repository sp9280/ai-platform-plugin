"""Universal CLI for ShipGuard: works with any AI agent, shell tool, or CI pipeline."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core


def adapter_config(kind, plugin_dir):
    guard_path = os.path.join(plugin_dir, "scripts", "guard.py").replace("\\", "/")
    mcp_path = os.path.join(plugin_dir, "scripts", "mcp_server.py").replace("\\", "/")
    if kind == "antigravity":
        return json.dumps({
            "hooks": {"shipguard-gate": {"PreToolUse": [{"matcher": "run_command|write_to_file|replace_file_content|multi_replace_file_content",
                                                         "hooks": [{"type": "command", "command": f"python {guard_path}", "timeout": 10}]}]}},
            "mcpServers": {"shipguard": {"command": "python", "args": [mcp_path]}},
        }, indent=2)
    if kind == "claude":
        return json.dumps({
            "hooks": {"PreToolUse": [{"matcher": "Bash|Write|Edit|MultiEdit",
                                      "hooks": [{"type": "command", "command": f"python {guard_path} --format claude"}]}]},
            "mcpServers": {"shipguard": {"command": "python", "args": [mcp_path]}},
        }, indent=2)
    if kind == "cursor":
        return json.dumps({
            "hooks": {"beforeShellExecution": [{"command": f"python {guard_path} --format cursor"}]},
            "mcpServers": {"shipguard": {"command": "python", "args": [mcp_path]}},
        }, indent=2)
    if kind == "mcp":
        return json.dumps({"mcpServers": {"shipguard": {"command": "python", "args": [mcp_path]}}}, indent=2)
    return (
        "# ShipGuard Universal Agent Instructions\n"
        f"Run `python {os.path.join(plugin_dir, 'scripts', 'shipguard.py').replace(chr(92), '/')} brief .` to orient yourself.\n"
        f"Run `python {os.path.join(plugin_dir, 'scripts', 'shipguard.py').replace(chr(92), '/')} check .` before finishing.\n"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(prog="shipguard", description="Universal AI agent safety & productivity CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    for name in ("brief", "tree", "graph", "health", "scan", "check"):
        p = sub.add_parser(name)
        p.add_argument("path", nargs="?", default=".")

    p_search = sub.add_parser("search")
    p_search.add_argument("query")
    p_search.add_argument("path", nargs="?", default=".")

    sub.add_parser("audit")

    p_ad = sub.add_parser("adapter")
    p_ad.add_argument("agent", choices=["antigravity", "claude", "cursor", "mcp", "agents"])

    args = parser.parse_args(argv)
    plugin_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    if args.cmd == "brief":
        print(core.project_brief(os.path.abspath(args.path)))
    elif args.cmd == "tree":
        print(core.tree(os.path.abspath(args.path)))
    elif args.cmd == "graph":
        print(core.graph(os.path.abspath(args.path)))
    elif args.cmd == "health":
        print(core.code_health(os.path.abspath(args.path)))
    elif args.cmd == "scan":
        print(core.scan(os.path.abspath(args.path)))
    elif args.cmd == "check":
        out = core.ship_check(os.path.abspath(args.path))
        print(out)
        if "FAIL " in out:
            return 1
    elif args.cmd == "search":
        print(core.find_symbol(os.path.abspath(args.path), args.query))
    elif args.cmd == "audit":
        print(core.read_audit_log())
    elif args.cmd == "adapter":
        print(adapter_config(args.agent, plugin_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
