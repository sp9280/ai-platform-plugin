"""Build dist/shipguard.zip without caches, logs, or env files."""
import os, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "__pycache__", "dist"}
SKIP_FILES = {".env", ".shipguard-audit.jsonl", "audit_log.jsonl", "SHIPGUARD_REPORT.md", "LAST_TEST.log"}

os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
with zipfile.ZipFile(os.path.join(ROOT, "dist", "shipguard.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in sorted(names):
            if n not in SKIP_FILES:
                full = os.path.join(base, n)
                z.write(full, os.path.join("shipguard", os.path.relpath(full, ROOT)))
print("Built dist/shipguard.zip")
