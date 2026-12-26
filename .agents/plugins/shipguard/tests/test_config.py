import json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from guard import decide


def call(name, **args):
    return {"toolCall": {"name": name, "args": args}}


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as f:
            f.write(text)

    def test_project_deny_rule(self):
        self.write(".shipguard.json", json.dumps({"deny_commands": ["terraform destroy"]}))
        r = decide(call("run_command", CommandLine="terraform destroy -auto-approve"), root=self.root)
        self.assertEqual(r["decision"], "deny")

    def test_settings_are_protected(self):
        r = decide(call("write_to_file", TargetFile=".shipguard.json", CodeContent="{}"), root=self.root)
        self.assertEqual(r["decision"], "force_ask")

    def test_ignored_env_needs_approval(self):
        secret = "API_KEY=" + "q7Zp" + "2LmX9vRt4KbN"
        payload = call("write_to_file", TargetFile=".env", CodeContent=secret)
        self.assertEqual(decide(payload, root=self.root)["decision"], "deny")
        self.write(".gitignore", ".env\n")
        self.assertEqual(decide(payload, root=self.root)["decision"], "force_ask")

    def test_corrupt_config_forces_approval(self):
        self.write(".shipguard.json", '{"deny_commands": ["rm",]}')
        r = decide(call("run_command", CommandLine="ls -la"), root=self.root)
        self.assertEqual(r["decision"], "force_ask")


if __name__ == "__main__":
    unittest.main()
