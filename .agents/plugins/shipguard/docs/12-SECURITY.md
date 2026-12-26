# Security
## Covered
AWS, Google, GitHub, OpenAI, Anthropic, Slack, Stripe, HuggingFace, npm, SendGrid, Discord webhooks, Bearer tokens, JWT, database URLs with credentials, private key headers, quoted password-like assignments, high-entropy secret assignments (Shannon entropy), sensitive file targets (`.env*`, `.pem`, `.key`, `id_rsa`), and destructive/risky/obfuscated Unix + Windows + infra commands (`base64 -d | sh`, `eval`, `python -c` destructive calls).
## Not covered
Obfuscated commands, scripts that delete files, git history, unknown key formats, file edits made by shell scripts.
## Data
Runs locally and sends nothing over the network.
