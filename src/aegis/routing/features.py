"""Pre-inference feature extraction for learned routing (strictly no post-inference leakage)."""

from __future__ import annotations

import re
from typing import Any

PRE_INFERENCE_FEATURE_NAMES = [
    "char_length",
    "estimated_tokens",
    "line_count",
    "numeric_field_count",
    "missing_field_cue",
    "layout_complexity",
    "non_ascii_ratio",
    "currency_mentions",
    "discount_cue",
    "model_idx",
]

FORBIDDEN_LEAKAGE_KEYS = frozenset(
    {
        "response_text",
        "output_tokens",
        "generated_length",
        "schema_valid",
        "record_exact_match",
        "expected_output",
        "actual_latency_ms",
    }
)

_NUM_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")
_CURR_RE = re.compile(r"\b(?:USD|EUR|GBP|CAD|AUD)\b|[$€£]", re.IGNORECASE)
_MISSING_CUE_RE = re.compile(r"\b(?:n/a|na|unknown|missing|tbd|none|null)\b", re.IGNORECASE)


def extract_pre_inference_features(text: str, model_idx: int = 0) -> dict[str, float]:
    """Extract features strictly from raw input text and candidate index before inference."""
    char_len = len(text)
    est_tokens = max(1, char_len // 4)
    line_count = text.count("\n") + 1
    num_count = len(_NUM_RE.findall(text))
    missing_cue = 1.0 if _MISSING_CUE_RE.search(text) else 0.0
    delimiters = sum(text.count(ch) for ch in ("|", "\t", ";", ":", "-", ","))
    layout_complexity = round(delimiters / max(1, line_count), 4)
    non_ascii = sum(1 for ch in text if ord(ch) > 127)
    non_ascii_ratio = round(non_ascii / max(1, char_len), 4)
    currency_mentions = float(len(_CURR_RE.findall(text)))
    discount_cue = 1.0 if "discount" in text.lower() else 0.0

    feats = {
        "char_length": float(char_len),
        "estimated_tokens": float(est_tokens),
        "line_count": float(line_count),
        "numeric_field_count": float(num_count),
        "missing_field_cue": missing_cue,
        "layout_complexity": layout_complexity,
        "non_ascii_ratio": non_ascii_ratio,
        "currency_mentions": currency_mentions,
        "discount_cue": discount_cue,
        "model_idx": float(model_idx),
    }
    assert not (FORBIDDEN_LEAKAGE_KEYS & set(feats.keys()))
    return feats


def features_to_vector(features: dict[str, Any]) -> list[float]:
    """Convert feature dict to ordered vector matching PRE_INFERENCE_FEATURE_NAMES."""
    for forbidden in FORBIDDEN_LEAKAGE_KEYS:
        if forbidden in features:
            raise ValueError(f"Post-inference leakage feature detected: {forbidden}")
    return [float(features[name]) for name in PRE_INFERENCE_FEATURE_NAMES]
