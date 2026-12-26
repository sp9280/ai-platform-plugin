import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from detect import find_secrets

RANDOM = "q7Zp" + "2LmX9vRt4KbN"  # built at runtime so scanners skip this file


class DetectTests(unittest.TestCase):
    def test_real_looking_values(self):
        self.assertTrue(find_secrets('password = "' + RANDOM + '"'))
        self.assertTrue(find_secrets("API_KEY=" + RANDOM))
        self.assertTrue(find_secrets("api_key=" + RANDOM))
        self.assertIn("OpenAI key", find_secrets("sk-" + "aB3dE6gH9jK2mN5pQ8sT1vW4"))

    def test_placeholders_pass(self):
        for text in (
            'password = "changeme12345"',
            'token: "your_token_here"',
            'secret="aaaaaaaaaaaaaaaa"',
            "API_KEY=${API_KEY}",
        ):
            with self.subTest(text=text):
                self.assertEqual(find_secrets(text), [])

    def test_database_url(self):
        url = "postgres" + "://admin:" + RANDOM + "@db.local/app"
        self.assertIn("Database URL with credentials", find_secrets(url))


if __name__ == "__main__":
    unittest.main()
