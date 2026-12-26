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

KEY_FILES = {
    "package.json": "Node.js (npm test)",
    "pyproject.toml": "Python (pytest / unittest)",
    "requirements.txt": "Python (pip)",
    "setup.py": "Python (setuptools)",
    "cargo.toml": "Rust (cargo test)",
    "go.mod": "Go (go test ./...)",
    "makefile": "Make",
    "dockerfile": "Docker",
    "plugin.json": "Agent Plugin",
    "agents.md": "Universal Agent Instructions",
    "claude.md": "Claude Code Instructions",
    "readme.md": "Documentation",
}

SYMBOL_RX = re.compile(
    r"^\s*(?:async\s+)?(?:def|class|function|export\s+(?:async\s+)?(?:function|class|const)|"
    r"fn|struct|enum|trait|impl|type|interface|func)\s+([A-Za-z_][\w]*)"
)

def project_brief(root):
    """Return a concise project overview (languages, manifests, test hints, file count)."""
    all_files = list(files(root))
    ext_counts = {}
    manifests = []
    tests = []
    for p in all_files:
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        low = rel.lower()
        base = os.path.basename(low)
        if base in KEY_FILES and "/" not in rel:
            manifests.append(f"{rel} ({KEY_FILES[base]})")
        if "test" in low:
            tests.append(rel)
        _, ext = os.path.splitext(base)
        if ext:
            ext_counts[ext] = ext_counts.get(ext, 0) + 1
    top_exts = ", ".join(f"{ext}:{n}" for ext, n in sorted(ext_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:8])
    lines = [
        f"Root: {os.path.abspath(root)}",
        f"Files: {len(all_files)} | Top extensions: {top_exts or 'none'}",
        "Manifests: " + (", ".join(manifests) if manifests else "none detected"),
        f"Test files ({len(tests)}): " + (", ".join(tests[:10]) if tests else "none detected"),
    ]
    return "\n".join(lines)

def find_symbol(root, query, limit=50):
    """Find symbol definitions (and fallback text matches) across project files."""
    q = (query or "").strip().lower()
    if not q:
        return "Provide a non-empty query."
    defs, fallback = [], []
    for p in files(root):
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        for i, line in enumerate(read(p).splitlines(), 1):
            m = SYMBOL_RX.match(line)
            if m and q in m.group(1).lower():
                defs.append(f"{rel}:{i} [def] {line.strip()[:120]}")
                if len(defs) >= limit:
                    return "\n".join(defs)
            elif q in line.lower() and len(fallback) < limit:
                fallback.append(f"{rel}:{i} {line.strip()[:120]}")
    hits = defs or fallback
    return "\n".join(hits[:limit]) or f"No matches for '{query}'."
