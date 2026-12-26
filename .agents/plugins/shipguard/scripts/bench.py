"""Time the hook as Antigravity would run it: one new process per call."""
import json, os, statistics, subprocess, sys, tempfile, time

GUARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard.py")
payload = json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "ls -la"}}})
times = []
with tempfile.TemporaryDirectory() as tmp:
    for _ in range(30):
        start = time.perf_counter()
        subprocess.run([sys.executable, GUARD], input=payload, text=True, capture_output=True, cwd=tmp, check=True)
        times.append((time.perf_counter() - start) * 1000)
print(f"median {statistics.median(times):.0f} ms, slowest {max(times):.0f} ms over 30 runs")
