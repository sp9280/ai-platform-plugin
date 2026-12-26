"""Install, update, or uninstall ShipGuard: python install.py /path/to/project [--update|--uninstall]"""
import argparse, json, os, shutil, subprocess, sys

SOURCE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def quote(s):
    return f'"{s}"'


def install(project, source=SOURCE, update=False):
    project = os.path.abspath(project)
    if not os.path.isdir(project):
        raise SystemExit("Project folder not found.")
    dest = os.path.join(project, ".agents", "plugins", "shipguard")
    if os.path.exists(dest):
        if not update:
            raise SystemExit("Already installed. Pass --update to refresh or --uninstall to remove.")
        shutil.rmtree(dest)
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist", ".env", ".shipguard-*"))
    script = lambda n: os.path.join(dest, "scripts", n)
    hooks_path = os.path.join(dest, "hooks.json")
    with open(hooks_path, encoding="utf-8") as f:
        hooks = json.load(f)
    hooks["shipguard-gate"]["PreToolUse"][0]["hooks"][0]["command"] = f"{quote(sys.executable)} {quote(script('guard.py'))}"
    with open(hooks_path, "w", encoding="utf-8") as f:
        json.dump(hooks, f, indent=2)
    with open(os.path.join(dest, "mcp_config.json"), "w", encoding="utf-8") as f:
        json.dump({"mcpServers": {"tools": {"command": sys.executable, "args": [script("mcp_server.py")]}}}, f, indent=2)
    return dest


def uninstall(project):
    project = os.path.abspath(project)
    dest = os.path.join(project, ".agents", "plugins", "shipguard")
    if os.path.exists(dest):
        shutil.rmtree(dest)
    hook = os.path.join(project, ".git", "hooks", "pre-commit")
    if os.path.isfile(hook):
        with open(hook, encoding="utf-8") as f:
            txt = f.read()
        if "shipguard" in txt.lower() and len(txt.splitlines()) <= 3:
            os.remove(hook)
    return dest


def git_hook(project, dest):
    r = subprocess.run(["git", "-C", project, "rev-parse", "--git-path", "hooks"], capture_output=True, text=True)
    if r.returncode:
        return "No git repo: pre-commit not installed."
    path = os.path.join(os.path.abspath(project), r.stdout.strip(), "pre-commit")
    if os.path.exists(path):
        return "A pre-commit hook already exists: left unchanged. Add ShipGuard to it by hand."
    os.makedirs(os.path.dirname(path), exist_ok=True)
    script = os.path.join(dest, "scripts", "precommit.py")
    with open(path, "w", newline="\n", encoding="utf-8") as f:
        f.write(f"#!/bin/sh\nexec {quote(sys.executable.replace(os.sep, '/'))} {quote(script.replace(os.sep, '/'))}\n")
    os.chmod(path, 0o755)
    return "Pre-commit hook installed."


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Install, update, or uninstall ShipGuard")
    p.add_argument("project")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--update", action="store_true")
    g.add_argument("--uninstall", action="store_true")
    args = p.parse_args()
    if args.uninstall:
        print("Uninstalled", uninstall(args.project))
    else:
        dest = install(args.project, update=args.update)
        print("Installed to", dest)
        print(git_hook(args.project, dest))
