"""Temporary hook: log the SHAPE of each payload (names only, never values), then ask."""
import json, os, sys
from root import find_root


def shape(x):
    if isinstance(x, dict):
        return {k: shape(v) for k, v in x.items()}
    if isinstance(x, list):
        return [shape(x[0])] if x else []
    return type(x).__name__


if __name__ == "__main__":
    try:
        p = json.load(sys.stdin)
        entry = {"tool": p.get("toolCall", {}).get("name"), "shape": shape(p)}
        with open(os.path.join(find_root(), ".shipguard-capture.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception:
        pass
    print(json.dumps({"decision": "force_ask", "reason": "ShipGuard capture mode"}))
