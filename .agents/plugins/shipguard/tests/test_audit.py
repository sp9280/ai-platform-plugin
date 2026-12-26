import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import audit


class AuditTests(unittest.TestCase):
    def test_only_gated_actions_logged(self):
        with tempfile.TemporaryDirectory() as root:
            audit.record("run_command", {"decision": "ask", "reason": "fine"}, root)
            audit.record("run_command", {"decision": "deny", "reason": "no"}, root)
            self.assertEqual(len(audit.entries(root)), 1)
            self.assertEqual(audit.summary(root), "deny: 1")

    def test_empty(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertIn("No blocked", audit.summary(root))


if __name__ == "__main__":
    unittest.main()
