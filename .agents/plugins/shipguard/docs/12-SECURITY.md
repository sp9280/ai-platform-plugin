# Security
## Covered
AWS, Google, GitHub, OpenAI, Anthropic, Slack, Stripe, JWT, database URLs with credentials, private key headers, quoted password-like assignments, high-entropy secret assignments (Shannon entropy), sensitive file targets (`.env*`, `.pem`, `.key`, `id_rsa`), and destructive/risky Unix + Windows + infra commands.
## Not covered
Obfuscated commands, scripts that delete files, git history, unknown key formats, file edits made by shell scripts.
## Data
Runs locally and sends nothing over the network.
