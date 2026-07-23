# OpenClaw configuration

This repository keeps the portable, non-secret parts of the local OpenClaw setup:

- agent workspace instructions and Markdown memory
- managed skills and their scripts
- custom extension source files

Local credentials, OAuth state, gateway tokens, device identity, sessions, logs,
SQLite databases, generated dependencies, PDFs, and the live `openclaw.json` are
excluded by `.gitignore`.

The live configuration must be restored separately through OpenClaw's configuration
commands or from a secure secret manager. Never commit the unredacted
`~/.openclaw/openclaw.json` file.
