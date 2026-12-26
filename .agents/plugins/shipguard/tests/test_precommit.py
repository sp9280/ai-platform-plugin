import os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from precommit import check


class PrecommitTests(unittest.TestCase):
    def test_staged_content_is_checked(self):
        with tempfile.TemporaryDirectory() as root:
            subprocess.run(["git", "init", "-q", root], check=True)
            path = os.path.join(root, "app.py")
            with open(path, "w", encoding="utf-8") as f:
                f.write("key = '" + "AKIA" + "B" * 16 + "'\n")
            subprocess.run(["git", "-C", root, "add", "app.py"], check=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write("clean\n")  # the staged copy still holds the key
            self.assertEqual(len(check(root)), 1)


if __name__ == "__main__":
    unittest.main()
