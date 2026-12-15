"""Log and payload redaction utilities to prevent secret or raw-invoice leakage."""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Any

_SECRET_PATTERNS = [
    re.compile(r"(sk-[A-Za-z0-9_-]{8,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9._-]{8,})", re.IGNORECASE),
    re.compile(r"(x-api-key\s*[:=]\s*\S+)", re.IGNORECASE),
    re.compile(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})"),
]


def redact_secrets(text: str) -> str:
    """Mask API keys, bearer tokens, and email addresses in log strings."""
    out = text
    for pat in _SECRET_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out


def summarize_redacted_invoice(raw_text: str) -> str:
    """Return a non-sensitive length + SHA-256 summary instead of raw invoice text."""
    digest = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:16]
    return f"<REDACTED_INVOICE len={len(raw_text)} sha256={digest}>"


def redact_dict(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of a dict with sensitive keys and secrets redacted."""
    sensitive_keys = {"text", "raw_text", "api_key", "teacher_api_key", "authorization"}
    cleaned: dict[str, Any] = {}
    for k, v in payload.items():
        if k.lower() in sensitive_keys and isinstance(v, str):
            cleaned[k] = (
                summarize_redacted_invoice(v)
                if k.lower() in {"text", "raw_text"}
                else "[REDACTED]"
            )
        elif isinstance(v, str):
            cleaned[k] = redact_secrets(v)
        elif isinstance(v, dict):
            cleaned[k] = redact_dict(v)
        else:
            cleaned[k] = v
    return cleaned


class RedactingLogFilter(logging.Filter):
    """Logging filter that scrubs secrets from log messages."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg)
        return True
