"""Project settings from .shipguard.json. Settings can only make the guard stricter."""
import json, os, re

PROTECTED = re.compile(r"(\.shipguard\.json|hooks\.json|mcp_config\.json|plugins[/\\]shipguard[/\\])")


def load_checked(root="."):
    """Return (config_dict, error_string_or_None). Corrupt JSON returns an error."""
    cfg_path = os.path.join(root, ".shipguard.json")
    if not os.path.exists(cfg_path):
        return {}, None
    try:
        with open(cfg_path, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return {}, "Invalid .shipguard.json: expected a JSON object."
        return data, None
    except ValueError as e:
        return {}, f"Corrupt .shipguard.json ({e})"
    except OSError as e:
        return {}, f"Unreadable .shipguard.json ({e})"


def load(root="."):
    data, _ = load_checked(root)
    return data


def env_is_ignored(root="."):
    try:
        with open(os.path.join(root, ".gitignore"), encoding="utf-8") as f:
            return any(tok in (".env", "*.env") for tok in f.read().split())
    except OSError:
        return False
