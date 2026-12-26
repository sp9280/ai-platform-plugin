"""Append-only log of deny and force_ask decisions. Never stores arguments."""
import collections, json, os, time


def path(root="."):
    return os.environ.get("SHIPGUARD_AUDIT_LOG") or os.path.join(root, ".shipguard-audit.jsonl")


def record(tool, result, root="."):
    if result.get("decision") == "ask":
        return
    entry = {
        "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "tool": tool or "unknown",
        "decision": result["decision"],
        "reason": result["reason"],
    }
    target = path(root)
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    with open(target, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def entries(root="."):
    out = []
    try:
        with open(path(root), encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return out


def summary(root="."):
    counts = collections.Counter(e.get("decision", "?") for e in entries(root))
    return ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "No blocked or gated actions yet."
