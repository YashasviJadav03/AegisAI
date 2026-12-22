# Security Policy

- **Secrets**: Store all API keys and database URLs in `.env` (never commit `.env`).
- **Untrusted Input**: Raw invoice text is treated strictly as untrusted data; prompt-injection patterns are flagged via `src/aegis/security/injection.py`.
- **Log & Trace Redaction**: `RedactingLogFilter` masks bearer tokens, API keys, and emails; `DatabaseStore` persists SHA-256 `input_hash` only (no raw invoice text).
- **Reporting**: Open a private security advisory on GitHub if you discover a vulnerability.
