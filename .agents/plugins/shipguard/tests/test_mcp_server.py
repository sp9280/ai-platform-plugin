import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
GUARD_PY = os.path.join(SCRIPTS_DIR, "guard.py")
MCP_PY = os.path.join(SCRIPTS_DIR, "mcp_server.py")
CLI_PY = os.path.join(SCRIPTS_DIR, "shipguard.py")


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
            self.assertEqual(
                tool_names,
                {
                    "project_brief",
                    "repo_tree",
                    "import_graph",
                    "find_symbol",
                    "code_health",
                    "secret_scan",
                    "ship_check",
                    "audit_log",
                    "audit_summary",
                    "full_report",
                },
            )
            self.assertIn("README.md", responses[4]["result"]["content"][0]["text"])
            self.assertIn("PASS README present", responses[5]["result"]["content"][0]["text"])
            self.assertTrue(responses[6]["result"]["isError"])
            self.assertEqual(responses[7]["error"]["code"], -32601)

    def test_audit_log_records_deny_without_secret_and_serves_via_mcp(self):
        with tempfile.TemporaryDirectory() as tmp:
            log_file = os.path.join(tmp, "audit_log.jsonl")
            env = {**os.environ, "SHIPGUARD_AUDIT_LOG": log_file}
            fake_secret = "AKIA" + "D" * 16

            # Safe command should NOT be logged
            subprocess.run(
                [sys.executable, GUARD_PY],
                input=json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}}}),
                capture_output=True, text=True, env=env, timeout=5,
            )
            self.assertFalse(os.path.exists(log_file))

            # Secret write should be denied and logged WITHOUT the raw secret
            subprocess.run(
                [sys.executable, GUARD_PY],
                input=json.dumps({"toolCall": {"name": "write_to_file", "args": {"CodeContent": fake_secret}}}),
                capture_output=True, text=True, env=env, timeout=5,
            )
            # Risky command should be force_ask and logged
            subprocess.run(
                [sys.executable, GUARD_PY],
                input=json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "pip install flask"}}}),
                capture_output=True, text=True, env=env, timeout=5,
            )
            with open(log_file, encoding="utf-8") as f:
                raw_log = f.read()
            self.assertNotIn(fake_secret, raw_log)
            entries = [json.loads(line) for line in raw_log.splitlines() if line.strip()]
            self.assertEqual([e["decision"] for e in entries], ["deny", "force_ask"])

            # Query via MCP audit_log tool
            req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                              "params": {"name": "audit_log", "arguments": {"path": tmp}}}) + "\n"
            p = subprocess.run([sys.executable, MCP_PY], input=req, capture_output=True, text=True, env=env, timeout=5)
            self.assertEqual(p.returncode, 0)
            text = json.loads(p.stdout.splitlines()[0])["result"]["content"][0]["text"]
            self.assertIn("[deny] write_to_file", text)
            self.assertIn("[force_ask] run_command", text)
            self.assertNotIn(fake_secret, text)

    def test_universal_cli_and_adapters(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "app.py"), "w", encoding="utf-8") as f:
                f.write("def greet_user():\n    return 'hi'\n")
            p_brief = subprocess.run([sys.executable, CLI_PY, "brief", tmp], capture_output=True, text=True, timeout=5)
            self.assertEqual(p_brief.returncode, 0)
            self.assertIn(".py:1", p_brief.stdout)

            p_search = subprocess.run([sys.executable, CLI_PY, "search", "greet_user", tmp], capture_output=True, text=True, timeout=5)
            self.assertEqual(p_search.returncode, 0)
            self.assertIn("app.py:1 [def]", p_search.stdout)

            for agent in ("antigravity", "claude", "cursor", "mcp"):
                p_ad = subprocess.run([sys.executable, CLI_PY, "adapter", agent], capture_output=True, text=True, timeout=5)
                self.assertEqual(p_ad.returncode, 0)
                self.assertIn("mcpServers", json.loads(p_ad.stdout))

    def test_mcp_rejects_outside_workspace_path(self):
        with tempfile.TemporaryDirectory() as ws, tempfile.TemporaryDirectory() as outside:
            env = {**os.environ, "SHIPGUARD_WORKSPACE_ROOT": ws}
            req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                              "params": {"name": "repo_tree", "arguments": {"path": outside}}}) + "\n"
            p = subprocess.run([sys.executable, MCP_PY], input=req, capture_output=True, text=True, env=env, timeout=5)
            self.assertEqual(p.returncode, 0)
            self.assertTrue(json.loads(p.stdout.splitlines()[0])["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
