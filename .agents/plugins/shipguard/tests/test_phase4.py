import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from capture import shape
from root import find_root


class RootAndCaptureTests(unittest.TestCase):
    def test_root_from_install_path(self):
        script = os.path.abspath(os.path.join("proj", ".agents", "plugins", "shipguard", "scripts", "guard.py"))
        self.assertEqual(find_root(script), os.path.abspath("proj"))

    def test_shape_drops_values(self):
        self.assertNotIn("topsecret", str(shape({"args": {"CommandLine": "topsecret"}})))


if __name__ == "__main__":
    unittest.main()
