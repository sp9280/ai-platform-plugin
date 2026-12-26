"""Project settings from .shipguard.json. Settings can only make the guard stricter."""
import json, os, re

PROTECTED = re.compile(r"(\.shipguard\.json|hooks\.json|mcp_config\.json|plugins[/\\]shipguard[/\\])")


def load(root="."):
    try:
        with open(os.path.join(root, ".shipguard.json"), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def env_is_ignored(root="."):
    try:
        with open(os.path.join(root, ".gitignore"), encoding="utf-8") as f:
            return any(tok in (".env", "*.env") for tok in f.read().split())
    except OSError:
        return False
