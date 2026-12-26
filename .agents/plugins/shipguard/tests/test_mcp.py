import json, os, subprocess, sys, unittest

SERVER = os.path.join(os.path.dirname(__file__), "..", "scripts", "mcp_server.py")


class McpTests(unittest.TestCase):
    def test_lists_ten_tools(self):
        request = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
        out = subprocess.run(
            [sys.executable, SERVER],
            input=request,
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout
        self.assertEqual(len(json.loads(out)["result"]["tools"]), 10)


if __name__ == "__main__":
    unittest.main()
