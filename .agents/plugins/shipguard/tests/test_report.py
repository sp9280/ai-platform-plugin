import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from report import build


class ReportTests(unittest.TestCase):
    def test_sections(self):
        with tempfile.TemporaryDirectory() as root:
            text = build(root)
            for heading in ("Readiness", "Secret scan", "Gated actions", "Import graph"):
                self.assertIn("## " + heading, text)


if __name__ == "__main__":
    unittest.main()
