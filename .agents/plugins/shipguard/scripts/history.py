"""Scan lines added anywhere in git history. Reports commit and file, never values."""
import subprocess, sys
from detect import find_secrets


def scan_history(root="."):
    out = subprocess.run(
        ["git", "-C", root, "log", "--all", "-p", "--no-color", "--no-ext-diff", "--no-textconv", "--format=@@commit %h"],
        capture_output=True,
        text=True,
        errors="replace",
        check=True,
    ).stdout
    hits, commit, name = set(), "?", "?"
    for line in out.splitlines():
        if line.startswith("@@commit "):
            commit = line.split()[1]
        elif line.startswith("+++ "):
            name = line[6:]
        elif line.startswith("+"):
            for kind in find_secrets(line[1:]):
                hits.add(f"{commit} {name}: {kind}")
    return sorted(hits)


if __name__ == "__main__":
    found = scan_history(sys.argv[1] if len(sys.argv) > 1 else ".")
    print("\n".join(found) or "No matches in history.")
    sys.exit(1 if found else 0)
