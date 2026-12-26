"""Universal PreToolUse hook: normalizes payloads from Antigravity, Claude Code, Cursor, and generic/future agents."""
import argparse
import json
import re
import sys

import audit
import config
from core import SENSITIVE_FILES, find_secrets
from policy import strict, worst
from root import find_root

SHELL_TOOLS = {"run_command", "bash", "sh", "shell", "execute_command", "run_shell", "terminal", "beforeshellexecution"}
PATH_KEYS = ("TargetFile", "AbsolutePath", "file_path", "path", "target_file", "filename")


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def extract_call(payload):
    """Return (format_name, tool_name, args_obj) from any supported agent hook payload."""
    if "toolCall" in payload and isinstance(payload["toolCall"], dict):
        call = payload["toolCall"]
        return "antigravity", call.get("name", "unknown"), call.get("args", {})
    if "tool_name" in payload or "tool_input" in payload:
        return "claude", payload.get("tool_name", "unknown"), payload.get("tool_input", {})
    if "hook_event_name" in payload and "command" in payload:
        return "cursor", "run_command", {"command": payload.get("command", "")}
    if "command" in payload and isinstance(payload["command"], str):
        return "generic", "run_command", {"command": payload["command"]}
    name = payload.get("tool") or payload.get("name") or "unknown"
    args = payload.get("input") or payload.get("arguments") or payload.get("args") or payload
    return "generic", name, args


def format_response(fmt, decision, reason):
    """Format decision for the detected (or requested) agent protocol."""
    if fmt == "claude":
        mapped = "allow" if decision == "ask" else decision
        return {
            "decision": decision,
            "reason": reason,
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": mapped,
                "permissionDecisionReason": reason,
            },
        }
    if fmt == "cursor":
        mapped = "allow" if decision == "ask" else decision
        return {"decision": decision, "permission": mapped, "user_message": reason, "reason": reason}
    return {"decision": decision, "reason": reason}


def _target_path(args):
    if not isinstance(args, dict):
        return ""
    for k in PATH_KEYS:
        val = args.get(k)
        if isinstance(val, str):
            return val
    return ""


def _sensitive_target(target):
    if not target:
        return None
    base = target.replace("\\", "/").split("/")[-1].lower()
    if base in SENSITIVE_FILES or base.startswith(".env.") or base.endswith((".pem", ".key")):
        return base
    return None


def decide(payload, fmt=None, root="."):
    detected_fmt, tool_name, args = extract_call(payload)
    out_fmt = fmt if fmt and fmt != "auto" else detected_fmt
    values = list(strings(args))
    target = _target_path(args)
    is_shell = str(tool_name).lower() in SHELL_TOOLS

    hits = find_secrets("\n".join(values))
    if hits:
        is_env = not is_shell and bool(re.search(r"(^|[/\\])\.env$", target))
        if is_env and config.env_is_ignored(root):
            return format_response(out_fmt, "force_ask", "Secret going into an ignored .env file. Confirm.")
        return format_response(out_fmt, "deny", "Possible secret: " + ", ".join(hits) + ". Use an environment variable.")

    where = values if is_shell else [target]
    if any(config.PROTECTED.search(v) for v in where if v):
        return format_response(out_fmt, "force_ask", "This touches ShipGuard's own settings.")

    if is_shell:
        cfg, cfg_err = config.load_checked(root)
        if cfg_err:
            return format_response(out_fmt, "force_ask", f"{cfg_err}. Fix .shipguard.json or confirm.")
        for rule in cfg.get("deny_commands", []):
            if any(rule in v for v in values):
                return format_response(out_fmt, "deny", f"Blocked by project rule: {rule}")
        level = worst([strict(v) for v in values])
        return format_response(out_fmt, level, "ShipGuard command policy: " + level)

    sens = _sensitive_target(target)
    if sens:
        return format_response(out_fmt, "force_ask", f"Sensitive file target ({sens}): confirm before modifying.")
    return format_response(out_fmt, "ask", "No secret found.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--format", default="auto", choices=["auto", "antigravity", "claude", "cursor", "generic"])
    known, _ = parser.parse_known_args()
    try:
        payload = json.load(sys.stdin)
        root = find_root()
        result = decide(payload, fmt=known.format, root=root)
        if result["decision"] in ("deny", "force_ask"):
            _, tool_name, _ = extract_call(payload)
            try:
                audit.record(tool_name, result, root)
            except OSError:
                pass
        print(json.dumps(result))
    except Exception as e:  # always answer, a missing decision blocks the agent
        fmt_out = known.format if known.format != "auto" else "antigravity"
        print(json.dumps(format_response(fmt_out, "force_ask", f"ShipGuard error: {type(e).__name__}")))
