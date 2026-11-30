# Privacy and security rules

- Use synthetic data in tests and examples. Never copy personal records, work documents, database dumps, cookies, credentials, or private keys into the repository or build output.
- Inspect sensitive files locally using the minimum data needed. Do not print their contents, secrets, or personal identifiers in chat, command output, logs, issues, or reports. Report findings with values redacted.
- Do not send private files or personal data to external APIs, online scanners, analytics, or third-party AI services without the user's explicit authorization for the specific data and destination.
- Keep secrets server-side in environment variables or a secret manager. Never embed them in browser bundles, VITE variables, URLs, screenshots, or source maps.
- Keep local servers bound to loopback by default. Require authorization for reading reports, exporting data, and modifying local files. Reject cross-origin requests and hostile Host headers.
- Publish only the explicit public build directory. Never publish the repository root, logs, local databases, backups, or signing material.
- Run `python3 scripts/check-private-files.py` and redacted Gitleaks checks before committing or publishing. Check commit history as well as the current snapshot. Do not disable checks to make a build pass.
- A check failure must block the operation. Investigate the cause and fix it; do not silently add broad exceptions.
- Treat exposed credentials as compromised even after deleting the file. Explain the need for revocation or rotation and coordinate any destructive history rewrite separately.
- These instructions and repository hooks are safeguards, not endpoint security or a guarantee that all personal data is detected. State exactly what was checked and what remains outside access.
