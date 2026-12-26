import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from guard import decide

def cmd(c): return decide({"toolCall": {"name": "run_command", "args": {"CommandLine": c}}})["decision"]

class GuardTests(unittest.TestCase):
    def test_destructive_denied(self):
        self.assertEqual(cmd("rm -rf /"), "deny")
        self.assertEqual(cmd("git push --force"), "deny")
    def test_risky_needs_approval(self):
        self.assertEqual(cmd("npm install left-pad"), "force_ask")
    def test_safe_uses_normal_permissions(self):
        self.assertEqual(cmd("ls"), "ask")
    def test_secret_write_denied(self):
        fake = "AKIA" + "A" * 16
        r = decide({"toolCall": {"name": "write_to_file", "args": {"CodeContent": fake}}})
        self.assertEqual(r["decision"], "deny")

if __name__ == "__main__":
    unittest.main()
