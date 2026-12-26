import json, os, subprocess, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from install import install, git_hook


class InstallTests(unittest.TestCase):
    def test_install_in_folder_with_spaces(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = os.path.join(tmp, "my project")
            os.mkdir(project)
            subprocess.run(["git", "init", "-q", project], check=True)
            dest = install(project)
            self.assertIn("installed", git_hook(project, dest))
            self.assertIn("unchanged", git_hook(project, dest))
            doctor = subprocess.run(
                [sys.executable, os.path.join(dest, "scripts", "doctor.py")],
                capture_output=True,
                text=True,
            )
            self.assertEqual(doctor.returncode, 0, doctor.stdout)
            with open(os.path.join(dest, "hooks.json"), encoding="utf-8") as f:
                self.assertIn("my project", json.load(f)["shipguard-gate"]["PreToolUse"][0]["hooks"][0]["command"])
            with self.assertRaises(SystemExit):
                install(project)


if __name__ == "__main__":
    unittest.main()
