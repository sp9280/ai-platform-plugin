"""Command policy that reads tokens, not raw text."""
import re, shlex

ORDER = {"ask": 0, "force_ask": 1, "deny": 2}
ROOTS = {"/", "/*", "~", "~/", "~/*", "*", "$HOME", "/home", "/etc", "/usr", "/var", "c:\\", "c:/", "\\"}
INSTALL = {"npm", "pnpm", "yarn", "pip", "pip3", "uv", "cargo"}
SHELLS = {"sh", "bash", "zsh"}
INFRA_RISK = {"docker", "kubectl", "terraform"}
INFRA_SUBS = {"push", "rm", "rmi", "delete", "apply", "destroy", "prune"}


def worst(results):
    return max(results, key=ORDER.get, default="ask")


def segments(cmd):
    lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    seg, piped = [], False
    for tok in lex:
        if tok and set(tok) <= set(";&|()"):
            if seg:
                yield seg, piped
            seg, piped = [], tok == "|"
        else:
            seg.append(tok)
    if seg:
        yield seg, piped


def one(words, piped):
    while words and (words[0] in ("sudo", "env", "nohup") or re.match(r"^\w+=", words[0])):
        if words[0] == "sudo":
            return worst(["force_ask", one(words[1:], piped)])
        words = words[1:]
    if not words:
        return "ask"
    prog, args = words[0].rsplit("/", 1)[-1].rsplit("\\", 1)[-1], words[1:]
    prog_low = prog.lower()
    short = "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))

    if prog_low in SHELLS:
        if "c" in short and args:
            return classify(args[-1])
        return "force_ask" if piped else "ask"
    if prog_low in ("python", "python3") and "-c" in args:
        code = args[args.index("-c") + 1] if args.index("-c") + 1 < len(args) else ""
        if re.search(r"(?:shutil\.rmtree|os\.system\s*\(\s*['\"]rm\s+-rf)", code):
            return "deny"
    if prog_low == "rm":
        recursive = "r" in short.lower() or "--recursive" in args
        force = "f" in short or "--force" in args
        if recursive and force and any(a.lower() in ROOTS or a.rstrip("/").lower() in ROOTS for a in args):
            return "deny"
        return "force_ask"
    if prog_low in ("remove-item", "ri", "del", "rmdir"):
        joined = " ".join(args).lower()
        if any(r in joined for r in ("c:\\", "c:/", "c:", "/*", "*")) and any(f in joined for f in ("-recurse", "-force", "/s", "/q")):
            return "deny"
        return "force_ask"
    if prog_low.startswith("mkfs") or (prog_low == "dd" and any(a.startswith("of=/dev/") for a in args)):
        return "deny"
    if prog_low == "chmod" and "-R" in args and "777" in args and any(a in ROOTS for a in args):
        return "deny"
    if prog_low == "git":
        if "push" in args:
            if "--force" in args or "f" in short or any(a.startswith("+") for a in args):
                return "deny"
            return "force_ask"
        if {"reset", "clean"} & set(args) or ("branch" in args and "-D" in args):
            return "force_ask"
        return "ask"
    if any(re.search(r"(?i)\bdrop\s+database\b", a) for a in args) and prog_low not in ("echo", "grep"):
        return "deny"
    if prog_low in INSTALL and {"install", "i", "add", "publish"} & set(args):
        return "force_ask"
    if prog_low in INFRA_RISK and (INFRA_SUBS & set(args)):
        return "force_ask"
    if prog_low in ("eval", "invoke-expression", "iex") or any(a.lower() == "-encodedcommand" for a in args):
        return "force_ask"
    return "force_ask" if "deploy" in words else "ask"


def classify(cmd):
    if re.search(r"(?i)\bdrop\s+database\b", cmd) and not re.match(r"^\s*(?:echo|grep)\b", cmd):
        return "deny"
    try:
        segs = list(segments(cmd))
        # Detect base64 -d | sh
        for idx in range(len(segs) - 1):
            w0, _ = segs[idx]
            w1, p1 = segs[idx + 1]
            if w0 and w0[0].rsplit("/", 1)[-1] == "base64" and ({"-d", "--decode"} & set(w0)) and p1 and w1[0].rsplit("/", 1)[-1] in SHELLS:
                return "deny"
        result = worst([one(w, p) for w, p in segs])
    except (ValueError, RecursionError):
        return "force_ask"
    if "$(" in cmd or "`" in cmd:
        result = worst([result, "force_ask"])
    return result


SAFE = {"ls", "pwd", "cat", "head", "tail", "wc", "grep"}


def strict(cmd):
    level = classify(cmd)
    if level != "ask":
        return level
    if re.search(r"[<>$`]", cmd):
        return "force_ask"
    try:
        segs = list(segments(cmd))
    except (ValueError, RecursionError):
        return "force_ask"
    if not segs:
        return "force_ask"
    ok = all(words and words[0].rsplit("/", 1)[-1] in SAFE for words, _ in segs)
    return "ask" if ok else "force_ask"
