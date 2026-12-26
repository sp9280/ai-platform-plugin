"""Secret detection with placeholder and randomness filters."""
import math, re

KNOWN = {
    "AWS access key": r"AKIA[0-9A-Z]{16}",
    "Google API key": r"AIza[0-9A-Za-z_\-]{35}",
    "GitHub token": r"(gh[pousr]_[0-9A-Za-z]{36}|github_pat_[0-9A-Za-z_]{60,})",
    "OpenAI key": r"sk-(?:proj-)?[A-Za-z0-9\-_]{20,}",
    "Anthropic key": r"sk-ant-[A-Za-z0-9\-_]{20,}",
    "Slack token": r"xox[baprs]-[0-9A-Za-z\-]{10,}",
    "Stripe live key": r"(?:sk|rk)_live_[0-9A-Za-z]{20,}",
    "HuggingFace token": r"hf_[A-Za-z0-9]{20,}",
    "npm token": r"npm_[A-Za-z0-9]{30,}",
    "SendGrid key": r"SG\.[A-Za-z0-9_\-]{16,}\.[A-Za-z0-9_\-]{16,}",
    "Discord webhook": r"https://discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_\-]+",
    "Bearer token": r"(?i)bearer\s+[A-Za-z0-9\-_\.]{24,}",
    "JWT token": r"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}",
    "Private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Database URL with credentials": r"(?i)(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^\s:/]+:[^\s@$<{]{6,}@",
}
QUOTED = r"""(?i)(?:api[_-]?key|secret|password|passwd|token|credential|auth[_-]?token)["']?\s*[:=]\s*["']([^"'\s]{12,})["']"""
ENVLINE = r"(?im)^[a-z0-9_]*(?:key|secret|token|password)[a-z0-9_]*=([^\s\"'$<{()]{16,})\s*$"
FAKE = re.compile(r"(?i)changeme|example|your[_-]|dummy|placeholder|xxxx|\$\{|<")


def entropy(s):
    if not s:
        return 0.0
    return -sum(s.count(c) / len(s) * math.log2(s.count(c) / len(s)) for c in set(s))


def find_secrets(text):
    hits = [name for name, rx in KNOWN.items() if re.search(rx, text)]
    for rx in (QUOTED, ENVLINE):
        for value in re.findall(rx, text):
            if not FAKE.search(value) and entropy(value) >= 3.0:
                hits.append("Hardcoded secret")
    return sorted(set(hits))
