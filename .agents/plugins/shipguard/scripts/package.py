"""Build dist/shipguard.zip and dist/shipguard.zip.sha256 without caches, logs, or env files."""
import hashlib, os, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "__pycache__", "dist"}
SKIP_FILES = {".env", ".shipguard-audit.jsonl", ".shipguard-capture.jsonl", "audit_log.jsonl", "SHIPGUARD_REPORT.md", "LAST_TEST.log"}

dist_dir = os.path.join(ROOT, "dist")
os.makedirs(dist_dir, exist_ok=True)
zip_path = os.path.join(dist_dir, "shipguard.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for base, dirs, names in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for n in sorted(names):
            if n not in SKIP_FILES:
                full = os.path.join(base, n)
                z.write(full, os.path.join("shipguard", os.path.relpath(full, ROOT)))

digest = hashlib.sha256(open(zip_path, "rb").read()).hexdigest()
with open(zip_path + ".sha256", "w", encoding="utf-8") as f:
    f.write(f"{digest}  shipguard.zip\n")
print("Built dist/shipguard.zip (sha256:", digest[:12] + "...)")
