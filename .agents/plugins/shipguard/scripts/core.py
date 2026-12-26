"""Shared logic. Standard library only."""
from datetime import datetime, timezone
import json, os, re

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
SECRETS = {
    "AWS access key": r"AKIA[0-9A-Z]{16}",
    "Google API key": r"AIza[0-9A-Za-z_\-]{35}",
    "GitHub token": r"gh[pousr]_[0-9A-Za-z]{36}",
    "Private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Hardcoded secret": r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"\s]{12,}['\"]",
}
DENY = [r"\brm\s+-[a-zA-Z]*(rf|fr)[a-zA-Z]*\s+(/|~|\*)", r"\bmkfs\b", r"(?i)\bdrop\s+database\b",
        r"\bgit\s+push\b.*(--force(?!-with-lease)|\s-f\b)"]
ASK = [r"\brm\s", r"\bgit\s+(push|reset|clean)\b", r"\b(npm|pip|pnpm|yarn)\s+(install|i|add|publish)\b",
       r"\bsudo\b", r"\bcurl\b.*\|\s*(ba)?sh", r"\bdeploy\b"]

def find_secrets(text):
    return [name for name, rx in SECRETS.items() if re.search(rx, text)]

def classify(cmd):
    if any(re.search(p, cmd) for p in DENY): return "deny"
    if any(re.search(p, cmd) for p in ASK): return "force_ask"
    return "ask"

def files(root):
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for n in sorted(names):
            yield os.path.join(base, n)

def read(path):
    try:
        if os.path.getsize(path) > 500_000: return ""
        with open(path, encoding="utf-8") as f: return f.read()
    except (OSError, UnicodeDecodeError):
        return ""

def scan(root):
    hits = []
    for p in files(root):
        for i, line in enumerate(read(p).splitlines(), 1):
            for kind in find_secrets(line):
                hits.append(f"{os.path.relpath(p, root)}:{i} {kind}")
    return "\n".join(hits) or "No secrets matched."

def tree(root):
    return "\n".join(os.path.relpath(p, root).replace(os.sep, "/") for p in list(files(root))[:400])

def graph(root):
    edges = set()
    for p in files(root):
        src = os.path.relpath(p, root).replace(os.sep, "/")
        if p.endswith(".py"):
            found = re.findall(r"^\s*(?:from|import)\s+([\w\.]+)", read(p), re.M)
        elif p.endswith((".js", ".ts", ".jsx", ".tsx")):
            found = re.findall(r"""(?:from\s+|require\()['"]([^'"]+)['"]""", read(p))
        else:
            continue
        edges.update((src, t) for t in found)
    ids, out = {}, ["graph LR"]
    node = lambda s: f'{ids.setdefault(s, "n%d" % len(ids))}["{s}"]'
    out += [f"  {node(a)} --> {node(b)}" for a, b in sorted(edges)[:150]]
    return "\n".join(out)

def ship_check(root):
    names = {os.path.relpath(p, root).replace(os.sep, "/").lower() for p in files(root)}
    checks = {
        "README present": "readme.md" in names,
        "License present": any(n.startswith("license") for n in names),
        ".gitignore present": ".gitignore" in names,
        "Tests present": any("test" in n for n in names),
        "No secrets": scan(root) == "No secrets matched.",
    }
    return "\n".join(f"{'PASS' if v else 'FAIL'} {k}" for k, v in checks.items())

def default_audit_path():
    return os.environ.get("SHIPGUARD_AUDIT_LOG") or os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "audit_log.jsonl")
    )

def log_event(tool_name, decision, reason, log_path=None):
    """Append a hook decision event without recording raw secrets or args."""
    entry = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool": tool_name or "unknown",
        "decision": decision,
        "reason": reason,
    }
    target = log_path or default_audit_path()
    try:
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
        with open(target, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError:
        pass

def read_audit_log(_root=None, limit=50, log_path=None):
    """Return recent audit log entries formatted as text."""
    target = log_path or default_audit_path()
    try:
        with open(target, encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]
    except OSError:
        return "No audit events recorded."
    if not lines:
        return "No audit events recorded."
    out = []
    for line in lines[-limit:]:
        try:
            e = json.loads(line)
            out.append(f"{e.get('ts', '?')} [{e.get('decision', '?')}] {e.get('tool', '?')}: {e.get('reason', '')}")
        except ValueError:
            continue
    return "\n".join(out) or "No audit events recorded."
