"""Shared logic. Standard library only."""
from datetime import datetime, timezone
import json, os, re

from detect import find_secrets
from policy import classify

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}
SENSITIVE_FILES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}

def files(root):
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for n in sorted(names):
            yield os.path.join(base, n)

def read_checked(path):
    """Return (text, skip_reason_or_None)."""
    try:
        if os.path.getsize(path) > 500_000:
            return "", "too large (>500 KB)"
        with open(path, encoding="utf-8") as f:
            return f.read(), None
    except UnicodeDecodeError:
        return "", "binary or non-UTF-8"
    except OSError as e:
        return "", f"unreadable ({e.strerror or type(e).__name__})"

def read(path):
    text, _ = read_checked(path)
    return text

def safe_root(path, allowed_root=None):
    """Ensure path is an existing directory inside allowed_root (if set or via SHIPGUARD_WORKSPACE_ROOT)."""
    if not path or not os.path.isdir(path):
        return False
    base = allowed_root or os.environ.get("SHIPGUARD_WORKSPACE_ROOT")
    if not base:
        return True
    try:
        real_p = os.path.realpath(path)
        real_base = os.path.realpath(base)
        return os.path.commonpath([real_p, real_base]) == real_base
    except (OSError, ValueError):
        return False

def scan(root):
    hits = []
    skipped = []
    for p in files(root):
        rel = os.path.relpath(p, root).replace(os.sep, "/")
        text, skip_reason = read_checked(p)
        if skip_reason:
            skipped.append(f"SKIPPED {rel} ({skip_reason})")
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for kind in find_secrets(line):
                hits.append(f"{rel}:{i} {kind}")
    out = hits + skipped
    return "\n".join(out) or "No secrets matched."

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
    scan_out = scan(root)
    no_secrets = scan_out == "No secrets matched." or not any(
        not line.startswith("SKIPPED ") for line in scan_out.splitlines()
    )
    checks = {
        "README present": "readme.md" in names,
        "License present": any(n.startswith("license") for n in names),
        ".gitignore present": ".gitignore" in names,
        "Tests present": any("test" in n for n in names),
        "No secrets": no_secrets,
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
