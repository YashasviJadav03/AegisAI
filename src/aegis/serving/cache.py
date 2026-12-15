"""Exact normalized response cache (strictly no semantic similarity caching)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


def normalize_invoice_text(text: str) -> str:
    """Normalize whitespace deterministically without altering numbers or tokens."""
    return " ".join(text.strip().split())


def build_exact_cache_key(
    text: str,
    schema_version: str,
    prompt_version: str,
    model_id: str,
    policy_dict: dict[str, Any],
    tenant_id: str,
) -> str:
    """Build SHA-256 exact cache key isolated by tenant, policy, model, schema, and prompt."""
    normalized = normalize_invoice_text(text)
    payload = {
        "text": normalized,
        "schema_version": schema_version,
        "prompt_version": prompt_version,
        "model_id": model_id,
        "policy": policy_dict,
        "tenant_id": tenant_id,
    }
    encoded = json.dumps(payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


@dataclass
class ExactCache:
    """In-memory bounded exact cache (optional Redis backend can wrap same key contract)."""

    max_entries: int = 1024

    def __post_init__(self) -> None:
        self._store: dict[str, dict[str, Any]] = {}

    def get(self, key: str) -> dict[str, Any] | None:
        return self._store.get(key)

    def set(self, key: str, value: dict[str, Any]) -> None:
        if len(self._store) >= self.max_entries:
            oldest = next(iter(self._store))
            del self._store[oldest]
        self._store[key] = value
