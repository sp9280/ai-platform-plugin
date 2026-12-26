"""Shared logic. Standard library only."""
from datetime import datetime, timezone
import json, os, re

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
SECRETS = {
    "AWS access key": r"AKIA[0-9A-Z]{16}",
    "Google API key": r"AIza[0-9A-Za-z_\-]{35}",
    "GitHub token": r"gh[pousr]_[0-9A-Za-z]{36}",
    "OpenAI key": r"sk-(?:proj-)?[A-Za-z0-9]{20,}",
    "Anthropic key": r"sk-ant-[A-Za-z0-9\-_]{20,}",
    "Slack token": r"xox[baprs]-[0-9A-Za-z\-]{10,}",
    "Stripe live key": r"(?:sk|rk)_live_[0-9A-Za-z]{20,}",
    "HuggingFace token": r"hf_[A-Za-z0-9]{20,}",
    "npm token": r"npm_[A-Za-z0-9]{30,}",
    "SendGrid key": r"SG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,}",
    "Discord webhook": r"https://discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_\-]+",
    "Bearer token": r"(?i)bearer\s+[A-Za-z0-9\-_\.]{24,}",
    "JWT token": r"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}",
    "Database URL with credentials": r"(?i)(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s/'\"]+:[^@\s/'\"]+@",
    "Private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Hardcoded secret": r"(?i)(api[_-]?key|secret|password|passwd|token|auth[_-]?token)\s*[:=]\s*['\"][^'\"\s]{12,}['\"]",
}
DENY = [
    r"\brm\s+-[a-zA-Z]*(rf|fr)[a-zA-Z]*\s+(/|~|\*)",
    r"(?i)(?:\b(?:Remove-Item|ri|del|rmdir)\b.*(?:C:\\|/|\*).*-(?:Recurse|Force)|\b(?:del|rmdir)\s+/[sq]\s+(?:C:\\|\\|\*))",
    r"\bmkfs\b",
    r"\bdd\s+.*\bof=/dev/",
    r"\bchmod\s+-R\s+777\s+/",
    r"(?i)\bdrop\s+database\b",
    r"\bgit\s+push\b.*(--force(?!-with-lease)|\s-f\b)",
    r"\bbase64\b.*(-d|--decode).*\|\s*(?:ba)?sh\b",
    r"\bpython3?\s+-c\s+.*(?:shutil\.rmtree|os\.system\s*\(\s*['\"]rm\s+-rf)",
]
ASK = [
    r"\brm\s",
    r"\bgit\s+(push|reset|clean|branch\s+-D)\b",
    r"\b(npm|pip|pnpm|yarn|uv|cargo)\s+(install|i|add|publish)\b",
    r"\b(docker|kubectl|terraform)\s+(push|rm|rmi|delete|apply|destroy|system\s+prune)\b",
    r"(?i)\b(Invoke-Expression|iex|-EncodedCommand)\b",
    r"\beval\s+",
    r"\bsudo\b",
    r"\bcurl\b.*\|\s*(ba)?sh",
    r"\bdeploy\b",
]
SENSITIVE_FILES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
PLACEHOLDERS = ("example", "changeme", "your_key", "dummy", "placeholder", "xxxx", "test_key")

def _shannon_entropy(s):
    if not s:
        return 0.0
    from math import log2
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(s)
    return -sum((c / n) * log2(c / n) for c in counts.values())

def find_secrets(text):
    hits = []
    for name, rx in SECRETS.items():
        m = re.search(rx, text)
        if not m:
            continue
        if name == "Hardcoded secret" and any(p in m.group(0).lower() for p in PLACEHOLDERS):
            continue
        hits.append(name)
    # Entropy check for high-randomness quoted values assigned to secret-like names
    for m in re.finditer(r"(?i)(?:key|secret|token|password|credential)\w*\s*[:=]\s*['\"]([A-Za-z0-9+/=_\-]{16,})['\"]", text):
        val = m.group(1)
        if any(p in val.lower() for p in PLACEHOLDERS):
            continue
        if _shannon_entropy(val) >= 3.8 and "High-entropy secret" not in hits:
            hits.append("High-entropy secret")
    return hits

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
    gitignore_text = read(os.path.join(root, ".gitignore")) if ".gitignore" in names else ""
    env_ok = ".env" not in names or any(line.strip() in (".env", "*.env") for line in gitignore_text.splitlines())
    checks = {
        "README present": "readme.md" in names,
        "License present": any(n.startswith("license") for n in names),
        ".gitignore present": ".gitignore" in names,
        "Tests present": any("test" in n for n in names),
        "No secrets": scan(root) == "No secrets matched.",
        "No unignored .env": env_ok,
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

ENTRYPOINTS = {"main.py", "app.py", "cli.py", "server.py", "index.js", "index.ts", "main.go", "main.rs"}

def _git_branch(root):
    import subprocess
    try:
        r = subprocess.run(
            ["git", "-C", root, "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=2,
        )
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None

def project_brief(root):
    """Return a concise project overview (languages, manifests, entrypoints, tests, git branch)."""
    all_files = list(files(root))
    ext_counts = {}
    manifests = []
    entrypoints = []
    tests = []
    for p in all_files:
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        low = rel.lower()
        base = os.path.basename(low)
        if base in KEY_FILES and "/" not in rel:
            manifests.append(f"{rel} ({KEY_FILES[base]})")
        if base in ENTRYPOINTS:
            entrypoints.append(rel)
        if "test" in low:
            tests.append(rel)
        _, ext = os.path.splitext(base)
        if ext:
            ext_counts[ext] = ext_counts.get(ext, 0) + 1
    top_exts = ", ".join(f"{ext}:{n}" for ext, n in sorted(ext_counts.items(), key=lambda kv: (-kv[1], kv[0]))[:8])
    branch = _git_branch(root)
    lines = [
        f"Root: {os.path.abspath(root)}" + (f" (git: {branch})" if branch else ""),
        f"Files: {len(all_files)} | Top extensions: {top_exts or 'none'}",
        "Manifests: " + (", ".join(manifests) if manifests else "none detected"),
        "Entrypoints: " + (", ".join(entrypoints[:8]) if entrypoints else "none detected"),
        f"Test files ({len(tests)}): " + (", ".join(tests[:10]) if tests else "none detected"),
    ]
    return "\n".join(lines)

def code_health(root):
    """Summarize code LOC hotspots and TODO/FIXME/HACK markers."""
    code_exts = {".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".rs", ".java", ".c", ".cpp", ".rb", ".sh", ".ps1"}
    sizes = []
    todos = []
    total_loc = 0
    for p in files(root):
        _, ext = os.path.splitext(p.lower())
        if ext not in code_exts:
            continue
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        text = read(p)
        lines = text.splitlines()
        loc = len(lines)
        total_loc += loc
        sizes.append((loc, rel))
        for i, line in enumerate(lines, 1):
            if re.search(r"\b(TODO|FIXME|HACK|XXX)\b", line) and len(todos) < 25:
                todos.append(f"{rel}:{i} {line.strip()[:100]}")
    sizes.sort(reverse=True)
    top_files = ", ".join(f"{rel} ({loc}L)" for loc, rel in sizes[:5]) or "none"
    out = [
        f"Code files: {len(sizes)} | Total LOC: {total_loc}",
        f"Largest files: {top_files}",
        f"Markers ({len(todos)}):" + ("\n  " + "\n  ".join(todos) if todos else " none"),
    ]
    return "\n".join(out)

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
