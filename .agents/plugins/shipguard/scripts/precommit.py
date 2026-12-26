"""Block a git commit whose staged content looks like it holds a secret."""
import subprocess, sys
from detect import find_secrets


def git(*args, root="."):
    return subprocess.run(
        ["git", "-C", root, *args],
        capture_output=True,
        text=True,
        errors="replace",
        check=True,
    ).stdout


def check(root="."):
    bad = []
    names = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z", root=root)
    for name in filter(None, names.split("\0")):
        hits = find_secrets(git("show", f":{name}", root=root))
        if hits:
            bad.append(f"{name}: {', '.join(hits)}")
    return bad


if __name__ == "__main__":
    problems = check()
    for p in problems:
        print("ShipGuard blocked:", p, file=sys.stderr)
    sys.exit(1 if problems else 0)
