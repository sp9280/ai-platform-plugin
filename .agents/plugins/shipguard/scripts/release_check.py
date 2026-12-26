"""Refuse to release if basics are missing: python release_check.py 0.3.0"""
import json, os, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def problems(version, base=BASE):
    out = [
        f"{n} is missing"
        for n in ("README.md", "LICENSE", "SECURITY.md", "CHANGELOG.md")
        if not os.path.isfile(os.path.join(base, n))
    ]
    with open(os.path.join(base, "plugin.json"), encoding="utf-8") as f:
        if json.load(f).get("version") != version:
            out.append("plugin.json version differs")
    log = os.path.join(base, "CHANGELOG.md")
    if os.path.isfile(log):
        with open(log, encoding="utf-8") as f:
            if f"## {version}" not in f.read():
                out.append("CHANGELOG has no entry")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python release_check.py VERSION")
    found = problems(sys.argv[1])
    print("\n".join(found) or "Ready to release.")
    sys.exit(1 if found else 0)
