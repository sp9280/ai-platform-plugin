"""PreToolUse hook: reads JSON on stdin, prints a decision."""
import json, sys
from core import find_secrets, classify, log_event

def strings(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for v in x.values(): yield from strings(v)
    elif isinstance(x, list):
        for v in x: yield from strings(v)

def decide(payload):
    call = payload.get("toolCall", {})
    text = "\n".join(strings(call.get("args", {})))
    hits = find_secrets(text)
    if hits:
        return {"decision": "deny", "reason": "Possible secret: " + ", ".join(hits) + ". Use an environment variable."}
    if call.get("name") == "run_command":
        d = classify(text)
        return {"decision": d, "reason": "ShipGuard command policy: " + d}
    return {"decision": "ask", "reason": "No secret found."}

if __name__ == "__main__":
    try:
        payload = json.load(sys.stdin)
        result = decide(payload)
        if result["decision"] in ("deny", "force_ask"):
            tool_name = payload.get("toolCall", {}).get("name", "unknown")
            log_event(tool_name, result["decision"], result["reason"])
        print(json.dumps(result))
    except Exception as e:  # always answer, a missing decision blocks the agent
        print(json.dumps({"decision": "force_ask", "reason": f"ShipGuard error: {e}"}))
