import os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from history import scan_history
from release_check import problems


class HistoryTests(unittest.TestCase):
    def test_deleted_secret_is_still_found(self):
        with tempfile.TemporaryDirectory() as root:
            git = lambda *a: subprocess.run(
                ["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@t", *a],
                check=True,
                capture_output=True,
            )
            git("init", "-q")
            path = os.path.join(root, "a.py")
            for text in ("k = '" + "AKIA" + "C" * 16 + "'\n", "clean\n"):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                git("add", "a.py")
                git("commit", "-qm", "x")
            self.assertEqual(len(scan_history(root)), 1)


class ReleaseTests(unittest.TestCase):
    def test_missing_files_reported(self):
        with tempfile.TemporaryDirectory() as base:
            with open(os.path.join(base, "plugin.json"), "w", encoding="utf-8") as f:
                f.write('{"version": "0.1.0"}')
            self.assertEqual(len(problems("0.3.0", base)), 5)


if __name__ == "__main__":
    unittest.main()
