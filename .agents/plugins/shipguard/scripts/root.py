"""Find the project root even when the hook starts in another folder."""
import os


def find_root(script=__file__, cwd="."):
    parts = os.path.abspath(script).split(os.sep)
    if ".agents" in parts:
        return os.sep.join(parts[:parts.index(".agents")]) or os.sep
    return os.path.abspath(cwd)
