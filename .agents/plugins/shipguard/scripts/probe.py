"""Show how the guard decides on tricky inputs. Nothing here is executed."""
from guard import decide

CASES = [
    ("rm -rf /", "deny"),
    ("rm -r -f /", "deny"),
    ("rm --recursive --force ~", "deny"),
    ("rm -rf /tmp/build", "force_ask"),
    ("git push origin +main", "deny"),
    ("git push --force-with-lease", "force_ask"),
    ("echo 'rm -rf /'", "ask"),
    ("bash -c 'rm -rf /'", "deny"),
    ("ls && git reset --hard", "force_ask"),
]

if __name__ == "__main__":
    bad = 0
    for cmd, want in CASES:
        got = decide({"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}})["decision"]
        bad += got != want
        print(f"{'ok  ' if got == want else 'MISS'} want={want:9} got={got:9} {cmd}")
    print(f"{bad} of {len(CASES)} wrong")
