"""Universal PreToolUse hook: normalizes payloads from Antigravity, Claude Code, Cursor, and generic/future agents."""
import argparse
import json
import sys
from core import SENSITIVE_FILES, classify, find_secrets, log_event

SHELL_TOOLS = {"run_command", "bash", "sh", "shell", "execute_command", "run_shell", "terminal", "beforeshellexecution"}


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


def _sensitive_target(args):
    if not isinstance(args, dict):
        return None
    for k in ("TargetFile", "file_path", "path", "target_file", "filename"):
        val = args.get(k)
        if isinstance(val, str):
            base = val.replace("\\", "/").split("/")[-1].lower()
            if base in SENSITIVE_FILES or base.startswith(".env.") or base.endswith((".pem", ".key")):
                return base
    return None


def decide(payload, fmt=None):
    detected_fmt, tool_name, args = extract_call(payload)
    out_fmt = fmt if fmt and fmt != "auto" else detected_fmt
    text = "\n".join(strings(args))
    hits = find_secrets(text)
    if hits:
        reason = "Possible secret: " + ", ".join(hits) + ". Use an environment variable."
        return format_response(out_fmt, "deny", reason)
    if str(tool_name).lower() in SHELL_TOOLS:
        d = classify(text)
        return format_response(out_fmt, d, "ShipGuard command policy: " + d)
    sens = _sensitive_target(args)
    if sens:
        return format_response(out_fmt, "force_ask", f"Sensitive file target ({sens}): confirm before modifying.")
    return format_response(out_fmt, "ask", "No secret found.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--format", default="auto", choices=["auto", "antigravity", "claude", "cursor", "generic"])
    known, _ = parser.parse_known_args()
    try:
        payload = json.load(sys.stdin)
        result = decide(payload, fmt=known.format)
        if result["decision"] in ("deny", "force_ask"):
            _, tool_name, _ = extract_call(payload)
            log_event(tool_name, result["decision"], result["reason"])
        print(json.dumps(result))
    except Exception as e:  # always answer, a missing decision blocks the agent
        print(json.dumps(format_response(known.format if known.format != "auto" else "antigravity", "force_ask", f"ShipGuard error: {e}")))
