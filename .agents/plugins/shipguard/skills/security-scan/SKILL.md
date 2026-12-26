---
name: security-scan
description: Scan for hardcoded secrets. Use before commits, pushes, or submission.
---

# security-scan

1. Call `secret_scan`.
2. For each hit give file and line, without repeating the secret value.
3. Move it to an environment variable and add `.env` to `.gitignore`.
4. Tell the user to revoke any key already committed; deleting the line leaves it in git history.
5. Scan again.
