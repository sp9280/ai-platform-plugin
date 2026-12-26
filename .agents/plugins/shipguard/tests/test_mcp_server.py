import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
GUARD_PY = os.path.join(SCRIPTS_DIR, "guard.py")
MCP_PY = os.path.join(SCRIPTS_DIR, "mcp_server.py")


class SubprocessTests(unittest.TestCase):
    def test_guard_stdin_valid_and_malformed(self):
        p = subprocess.run(
            [sys.executable, GUARD_PY],
            input=json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf /"}}}),
            capture_output=True,
            text=True,
            timeout=5,
        )
        self.assertEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)["decision"], "deny")

        p_bad = subprocess.run(
            [sys.executable, GUARD_PY],
            input="not-json",
            capture_output=True,
            text=True,
            timeout=5,
        )
        self.assertEqual(p_bad.returncode, 0)
        self.assertEqual(json.loads(p_bad.stdout)["decision"], "force_ask")

    def test_mcp_server_stdio_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "README.md"), "w", encoding="utf-8") as f:
                f.write("# Demo\n")
            msgs = [
                {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "id": 2, "method": "ping"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "repo_tree", "arguments": {"path": tmp}}},
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "ship_check", "arguments": {"path": tmp}}},
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "unknown_tool", "arguments": {"path": tmp}}},
                {"jsonrpc": "2.0", "id": 7, "method": "nonexistent/method"},
            ]
            stdin_data = "\n".join(json.dumps(m) for m in msgs) + "\n"
            p = subprocess.run(
                [sys.executable, MCP_PY],
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=5,
            )
            self.assertEqual(p.returncode, 0)
            responses = {r["id"]: r for r in (json.loads(line) for line in p.stdout.splitlines() if line.strip())}
            self.assertEqual(responses[1]["result"]["serverInfo"]["name"], "shipguard")
            self.assertEqual(responses[2]["result"], {})
            tool_names = {t["name"] for t in responses[3]["result"]["tools"]}
            self.assertEqual(tool_names, {"repo_tree", "import_graph", "secret_scan", "ship_check"})
            self.assertIn("README.md", responses[4]["result"]["content"][0]["text"])
            self.assertIn("PASS README present", responses[5]["result"]["content"][0]["text"])
            self.assertTrue(responses[6]["result"]["isError"])
            self.assertEqual(responses[7]["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()
